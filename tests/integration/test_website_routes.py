"""
Integration tests for all website HTML and template routes (P11).
"""

import pytest
from pathlib import Path

from website.app import create_app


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
