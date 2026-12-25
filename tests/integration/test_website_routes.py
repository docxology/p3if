"""
Integration tests for all website HTML and template routes (P11).
"""

import os
import subprocess
import sys

import pytest
from pathlib import Path

from website.app import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
WEBSITE_DIR = REPO_ROOT / "website"


@pytest.fixture
def web_client():
    """Create a Flask test client for website route integration tests."""
    app = create_app(testing=True)
    return app.test_client()


class TestWebsiteTemplateRoutes:
    """Test all website template routes render with 200 OK and valid links."""

    def test_home_page(self, web_client):
        response = web_client.get("/")
        assert response.status_code == 200
        assert b"P3IF" in response.data

    def test_about_page(self, web_client):
        response = web_client.get("/about")
        assert response.status_code == 200
        assert b"About" in response.data or b"P3IF" in response.data

    def test_domains_index(self, web_client):
        response = web_client.get("/domains/")
        assert response.status_code == 200
        assert b"Domains" in response.data

    def test_domain_detail_page(self, web_client):
        response = web_client.get("/domains/healthcare")
        assert response.status_code == 200
        assert b"Health" in response.data or b"healthcare" in response.data

    def test_domain_patterns_page(self, web_client):
        response = web_client.get("/domains/healthcare/patterns")
        assert response.status_code == 200
        assert b"Patterns" in response.data

    def test_visualizations_index(self, web_client):
        response = web_client.get("/visualizations/")
        assert response.status_code == 200
        assert b"Visualizations" in response.data or b"Gallery" in response.data

    def test_visualizations_gallery_lists_committed_outputs(self, web_client):
        """The gallery reads the outputs/ directory the app actually serves."""
        response = web_client.get("/visualizations/")
        assert response.status_code == 200
        assert b"p3if_output_" in response.data

    def test_visualization_detail_for_committed_output(self, web_client):
        """An existing committed output directory renders instead of 404ing."""
        outputs_root = Path(__file__).resolve().parents[2] / "outputs"
        output_dirs = sorted(outputs_root.glob("p3if_output_*"))
        assert output_dirs, "expected committed output directories"

        response = web_client.get(f"/visualizations/{output_dirs[-1].name}")
        assert response.status_code == 200

    def test_gallery_reflects_configured_output_root(self, web_client, tmp_path, monkeypatch):
        """A fixture output directory is listed and renders through the detail route."""
        import website.routes.visualizations as viz_routes

        output_dir = tmp_path / "p3if_output_fixture"
        (output_dir / "visualizations" / "overview").mkdir(parents=True)
        monkeypatch.setattr(viz_routes, "OUTPUT_ROOT", tmp_path)

        listing = web_client.get("/visualizations/")
        assert listing.status_code == 200
        assert b"p3if_output_fixture" in listing.data

        detail = web_client.get("/visualizations/p3if_output_fixture")
        assert detail.status_code == 200

    def test_visualization_generate_form(self, web_client):
        response = web_client.get("/visualizations/generate")
        assert response.status_code == 200
        assert b"Generate" in response.data

    def test_docs_index(self, web_client):
        response = web_client.get("/docs/")
        assert response.status_code == 200
        assert b"Documentation" in response.data

    def test_docs_subpage(self, web_client):
        response = web_client.get("/docs/api/README")
        assert response.status_code == 200

    def test_dashboard_page(self, web_client):
        response = web_client.get("/visualizations/dashboard")
        assert response.status_code == 200
        assert b"P3IF" in response.data

    def test_cors_rejects_unrelated_origin(self, web_client):
        response = web_client.get("/api/v2/health", headers={"Origin": "https://evil.example"})
        assert response.status_code == 200
        assert "Access-Control-Allow-Origin" not in response.headers

    def test_cors_allows_local_origin(self, web_client):
        response = web_client.get("/api/v2/health", headers={"Origin": "http://localhost:5000"})
        assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:5000"

    def test_non_testing_app_uses_ephemeral_secret_key(self, monkeypatch):
        monkeypatch.delenv("FLASK_SECRET_KEY", raising=False)
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            app = create_app()

        assert app.secret_key != "p3if-development-key"
        assert len(app.secret_key) >= 32


class TestPortalLauncher:
    """The documented launchers must work without the repo root on sys.path."""

    def test_launcher_imports_with_website_dir_on_sys_path(self):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import runpy; ns = runpy.run_path('run.py', run_name='smoke'); "
                "assert ns['app'] is not None",
            ],
            cwd=WEBSITE_DIR,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr

    def test_app_module_imports_with_website_dir_on_sys_path(self):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        result = subprocess.run(
            [sys.executable, "-c", "import app; assert app.app is not None"],
            cwd=WEBSITE_DIR,
            env=env,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr


class TestCrossOriginProtection:
    """State-changing HTML routes must reject cross-origin submissions."""

    def test_cross_origin_form_post_is_rejected_without_creating_files(
        self, web_client, tmp_path, monkeypatch
    ):
        import website.routes.viz_generate as viz_generate

        monkeypatch.setattr(viz_generate, "OUTPUT_DIR", tmp_path)
        response = web_client.post(
            "/visualizations/generate",
            data={
                "domains": ["healthcare", "blockchain"],
                "viz_type": "network",
                "output_name": "evil_probe",
            },
            headers={"Origin": "https://evil.example"},
        )
        assert response.status_code == 403
        assert not (tmp_path / "evil_probe").exists()

    def test_missing_origin_form_post_is_rejected(self, web_client):
        response = web_client.post(
            "/visualizations/generate",
            data={
                "domains": ["healthcare", "blockchain"],
                "viz_type": "network",
                "output_name": "no_origin_probe",
            },
        )
        assert response.status_code == 403


class TestVisualizationGeneration:
    """The portal must build a real framework for visualization generation."""

    @pytest.mark.parametrize("viz_type", ["matrix", "network", "cube"])
    def test_generate_visualization_creates_output_and_redirects(
        self, web_client, tmp_path, monkeypatch, viz_type
    ):
        import website.routes.viz_generate as viz_generate

        monkeypatch.setattr(viz_generate, "OUTPUT_DIR", tmp_path)
        output_name = f"probe_{viz_type}"
        response = web_client.post(
            "/visualizations/generate",
            data={
                "domains": ["healthcare", "blockchain"],
                "viz_type": viz_type,
                "output_name": output_name,
            },
            headers={"Origin": "http://localhost"},
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith(f"/visualizations/{output_name}")
        generated = list((tmp_path / output_name / "visualizations").iterdir())
        assert generated, "visualization output was not created"
        assert any(path.stat().st_size > 0 for path in generated)

    def test_unknown_visualization_type_does_not_create_directory(
        self, web_client, tmp_path, monkeypatch
    ):
        import website.routes.viz_generate as viz_generate

        monkeypatch.setattr(viz_generate, "OUTPUT_DIR", tmp_path)
        response = web_client.post(
            "/visualizations/generate",
            data={
                "domains": ["healthcare", "blockchain"],
                "viz_type": "bogus",
                "output_name": "bogus_probe",
            },
            headers={"Origin": "http://localhost"},
        )
        assert response.status_code == 302
        assert not (tmp_path / "bogus_probe").exists()


class TestDomainStatistics:
    """Domain explorer pages must show real statistics from the domain JSON."""

    def test_domains_index_has_nonempty_stat_values(self, web_client):
        response = web_client.get("/domains/")
        assert response.status_code == 200
        assert b'domain-stat-value"></div>' not in response.data
        assert b">150<" in response.data

    def test_domain_detail_shows_totals_and_pattern_types(self, web_client):
        response = web_client.get("/domains/healthcare")
        assert response.status_code == 200
        assert b"150" in response.data
        assert b"50 patterns" in response.data
        assert b"Pattern Types" in response.data
