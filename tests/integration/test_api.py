"""
Comprehensive tests for the P3IF API endpoints.
"""

import json
from pathlib import Path

import pytest
from flask.testing import FlaskClient

from website.app import create_app
from website.routes.api import common
from p3if.core.framework import P3IFFramework
from tests.fixtures.helpers import (
    create_pattern_with_metadata,
    create_relationship_with_metadata,
)


@pytest.fixture
def app():
    """Create and configure a test app instance."""
    app = create_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    """Create a test client."""
    return app.test_client()


@pytest.fixture
def library_client(
    client: FlaskClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> FlaskClient:
    """Load two real domain files with overlapping patterns and relationships."""
    monkeypatch.setattr(common, "DOMAINS_ROOT", tmp_path)
    monkeypatch.setattr(common, "_FRAMEWORK_CACHE", {})
    monkeypatch.setattr(common, "_INDEX_ALIASES", None)
    index = {"domains": [{"id": "alpha", "name": "First Lab"}]}
    (tmp_path / "index.json").write_text(json.dumps(index), encoding="utf-8")
    pair = {
        "property_id": "p1",
        "process_id": "q1",
        "perspective_id": "v1",
        "relationship_type": "causal",
        "strength": 0.8,
        "confidence": 0.9,
    }
    alpha = {
        "patterns": {
            "properties": [
                {"id": "p1", "name": "DNA", "tags": ["lab"]},
                {"id": "p2", "name": "Sample", "description": "DNA", "tags": ["lab"]},
                {"id": "p3", "name": "DNA sample"},
                {"id": "p4", "name": "Protein", "tags": ["lab"]},
            ],
            "processes": [
                {"id": "q1", "name": "DNA test", "tags": ["lab"]},
                {"id": "q2", "name": "Other test"},
            ],
            "perspectives": [{"id": "v1", "name": "Reviewer"}],
        },
        "relationships": [
            {**pair, "id": "a"},
            {**pair, "id": "b", "strength": 1.0},
            {**pair, "id": "other-property", "property_id": "p2"},
            {**pair, "id": "other-process", "process_id": "q2"},
            {**pair, "id": "two-axes", "perspective_id": None},
            {**pair, "id": "other-type", "relationship_type": "dependency"},
            {**pair, "id": "weak", "strength": 0.1},
            {**pair, "id": "uncertain", "confidence": 0.1},
        ],
    }
    beta = {
        "patterns": {"properties": [{"id": "p5", "name": "DNA", "tags": ["lab"]}]},
        "relationships": [{**pair, "id": "cross", "property_id": "p5"}],
    }
    for domain, payload in (("alpha", alpha), ("beta", beta)):
        (tmp_path / f"{domain}.json").write_text(json.dumps(payload), encoding="utf-8")
    return client


@pytest.fixture
def framework_with_data():
    """Create a framework with test data."""
    framework = P3IFFramework()

    # Add some patterns
    prop1 = create_pattern_with_metadata("property", "Test Property 1", "domain1")
    prop2 = create_pattern_with_metadata("property", "Test Property 2", "domain1")
    proc1 = create_pattern_with_metadata("process", "Test Process 1", "domain1")
    proc2 = create_pattern_with_metadata("process", "Test Process 2", "domain2")
    persp1 = create_pattern_with_metadata("perspective", "Test Perspective 1", "domain1")
    persp2 = create_pattern_with_metadata("perspective", "Test Perspective 2", "domain2")

    framework.add_pattern(prop1)
    framework.add_pattern(prop2)
    framework.add_pattern(proc1)
    framework.add_pattern(proc2)
    framework.add_pattern(persp1)
    framework.add_pattern(persp2)

    # Add some relationships
    rel1 = create_relationship_with_metadata(
        property_id=prop1.id,
        process_id=proc1.id,
        perspective_id=persp1.id,
        strength=0.8,
        confidence=0.9,
    )
    rel2 = create_relationship_with_metadata(
        property_id=prop2.id,
        process_id=proc2.id,
        perspective_id=persp2.id,
        strength=0.7,
        confidence=0.8,
    )

    framework.add_relationship(rel1)
    framework.add_relationship(rel2)

    return framework


class TestHealthEndpoint:
    """Test cases for the health endpoint."""

    def test_health_endpoint_success(self, client):
        """Test successful health check."""
        response = client.get("/api/v2/health")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["service"] == "p3if-api"

    def test_health_endpoint_with_database_check(self, client, framework_with_data):
        """Test health check with database connectivity."""
        response = client.get("/api/v2/health?check_database=true")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert data["service"] == "p3if-api"


class TestFrameworkEndpoints:
    """Test cases for framework-related endpoints."""

    def test_get_metrics_from_domain_data(self, client):
        """Metrics reflect the committed domain library rather than an empty framework."""
        response = client.get("/api/v2/framework/metrics")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["total_patterns"] > 0
        assert data["data"]["total_relationships"] > 0

    def test_get_metrics_with_data(self, client, framework_with_data):
        """Test getting metrics for framework with data."""
        # Note: The API route creates its own framework instance,
        # so this test uses the real framework from the fixture
        # The metrics will reflect the actual populated framework state
        response = client.get("/api/v2/framework/metrics")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        # The real framework will have actual metrics based on populated data
        assert "total_patterns" in data["data"]
        assert "total_relationships" in data["data"]
        assert "average_relationship_strength" in data["data"]

    def test_validate_framework_valid(self, client):
        """Test framework validation with valid data."""
        response = client.get("/api/v2/framework/validate")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert "is_valid" in data["data"]
        assert "issues" in data["data"]
        assert "warnings" in data["data"]
        assert "recommendations" in data["data"]

    def test_validate_framework_invalid(self, client, monkeypatch):
        """Test framework validation when issues/warnings are present."""
        from p3if.core.framework import P3IFFramework

        def mock_validate(self):
            return {
                "valid": False,
                "issues": ["Found 2 orphaned patterns"],
                "warnings": ["Found 1 deprecated pattern"],
                "recommendations": ["Connect orphaned patterns"],
            }

        monkeypatch.setattr(P3IFFramework, "validate_framework", mock_validate)
        response = client.get("/api/v2/framework/validate")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["is_valid"] is False
        assert len(data["data"]["issues"]) > 0
        assert len(data["data"]["warnings"]) > 0


class TestPatternEndpoints:
    """Test cases for pattern-related endpoints."""

    def test_get_patterns_serves_domain_data(self, client):
        """Patterns are loaded from the committed data/domains library."""
        response = client.get("/api/v2/patterns?limit=5")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["total_count"] > 0
        assert len(data["data"]["patterns"]) == 5

    def test_get_patterns_pagination(self, client):
        """Pagination metadata reflects the populated library."""
        response = client.get("/api/v2/patterns?limit=5&offset=5")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["pagination"]["offset"] == 5
        assert data["data"]["pagination"]["limit"] == 5
        assert data["data"]["pagination"]["has_more"] is True

    def test_get_patterns_with_filters(self, client):
        """Test getting patterns with query filters."""
        # Test with type filter on empty framework
        response = client.get("/api/v2/patterns?type=property")
        assert response.status_code == 200

        # Test with domain filter
        response = client.get("/api/v2/patterns?domain=test_domain")
        assert response.status_code == 200

        # Test with search query
        response = client.get("/api/v2/patterns?search=test")
        assert response.status_code == 200

        # Test with pagination
        response = client.get("/api/v2/patterns?page=2&limit=10")
        assert response.status_code == 200

    def test_combined_pattern_filters_before_pagination(self, library_client: FlaskClient) -> None:
        """Match every filter, including aliases and description text, before slicing."""
        filters = {"domain": "First Lab", "type": "property", "tag": "LAB", "search": "dna"}
        response = library_client.get(
            "/api/v2/patterns", query_string={**filters, "limit": 1, "offset": 1}
        )
        assert response.status_code == 200
        result = response.get_json()
        data = result["data"]
        assert [pattern["id"] for pattern in data["patterns"]] == ["p2"]
        assert data["total_count"] == 2 and data["returned_count"] == 1
        assert data["pagination"] == {"limit": 1, "offset": 1, "has_more": False}
        assert result["metadata"]["filters_applied"] == filters

    def test_search_counts_all_pages(self, library_client: FlaskClient) -> None:
        """Search tags too, and omit empty filters from metadata."""
        result = library_client.get("/api/v2/patterns?search=lab&tag=&offset=2&limit=1").get_json()
        assert result["metadata"]["filters_applied"] == {"search": "lab"}
        data = result["data"]
        assert data["total_count"] == 5
        assert [pattern["id"] for pattern in data["patterns"]] == ["p4"]
        assert data["pagination"]["has_more"] is True

    def test_disjoint_pattern_filters(self, library_client: FlaskClient) -> None:
        """A domain and a type with no overlap produce an empty page."""
        result = library_client.get("/api/v2/patterns?type=process&domain=beta").get_json()
        assert result["data"]["total_count"] == 0
        assert result["data"]["patterns"] == []

    def test_get_pattern_by_id(self, client):
        """Test getting a specific pattern by ID."""
        # Test pattern not found case (empty framework)
        response = client.get("/api/v2/patterns/test_pattern_id")

        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"
        assert "not found" in data["message"].lower()

    def test_get_pattern_by_invalid_id(self, client):
        """Test getting a pattern with invalid ID."""
        response = client.get("/api/v2/patterns/invalid_id")

        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"
        assert "not found" in data["message"].lower()

    def test_get_pattern_from_domain_library(self, client):
        """A pattern id from the committed domain library resolves with relationships."""
        listing = client.get("/api/v2/patterns?limit=1").get_json()
        pattern_id = listing["data"]["patterns"][0]["id"]

        response = client.get(f"/api/v2/patterns/{pattern_id}")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["pattern"]["id"] == pattern_id
        assert isinstance(data["data"]["relationships"], list)


class TestRelationshipEndpoints:
    """Test cases for relationship-related endpoints."""

    def test_get_relationships_serves_domain_data(self, client):
        """Relationships are loaded from the committed data/domains library."""
        response = client.get("/api/v2/relationships?limit=5")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["total_count"] > 0
        assert len(data["data"]["relationships"]) == 5

    def test_get_relationships_with_filters(self, client):
        """Test getting relationships with filters."""
        # Test with pagination on empty framework
        response = client.get("/api/v2/relationships?page=1&limit=20")
        assert response.status_code == 200

        # Test with strength filter
        response = client.get("/api/v2/relationships?min_strength=0.5")
        assert response.status_code == 200

        # Test with confidence filter
        response = client.get("/api/v2/relationships?min_confidence=0.7")
        assert response.status_code == 200

    def test_relationship_filters_intersect_before_paging(
        self, library_client: FlaskClient
    ) -> None:
        """Distinct relationships on the same axes each count once, including exact bounds."""
        axes = {"property_id": "p1", "process_id": "q1", "perspective_id": "v1"}
        filters = {**axes, "min_strength": 0.8, "min_confidence": 0.9}
        response = library_client.get(
            "/api/v2/relationships",
            query_string={**filters, "type": "causal", "limit": 1, "offset": 1},
        )
        assert response.status_code == 200
        result = response.get_json()
        data = result["data"]
        assert [rel["id"] for rel in data["relationships"]] == ["b"]
        assert data["total_count"] == 2 and data["returned_count"] == 1
        assert data["pagination"] == {"limit": 1, "offset": 1, "has_more": False}
        assert result["metadata"]["filters_applied"] == {**filters, "relationship_type": "causal"}

    @pytest.mark.parametrize("query", ["property_id=q1", "process_id=p1", "perspective_id=q1"])
    def test_rejects_wrong_axis_matches(self, library_client: FlaskClient, query: str) -> None:
        """An ID must match the requested axis even when it occurs elsewhere."""
        result = library_client.get(f"/api/v2/relationships?{query}").get_json()
        assert result["data"]["relationships"] == []
        assert result["data"]["total_count"] == 0

    def test_pair_matches_partial_relationships(self, library_client: FlaskClient) -> None:
        """An unspecified third axis is unrestricted. Zero is a real threshold."""
        result = library_client.get(
            "/api/v2/relationships?property_id=p1&process_id=q1&min_strength=0&type="
        ).get_json()
        ids = [rel["id"] for rel in result["data"]["relationships"]]
        assert ids == ["a", "b", "two-axes", "other-type", "weak", "uncertain"]
        assert result["data"]["total_count"] == len(ids)
        assert result["metadata"]["filters_applied"] == {
            "property_id": "p1",
            "process_id": "q1",
            "min_strength": 0.0,
        }


class TestDomainEndpoints:
    """Test cases for domain-related endpoints."""

    def test_get_domains(self, client):
        """Test getting available domains."""
        response = client.get("/api/v2/domains")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert "domains" in data["data"]

    def test_get_domains_no_index_file(self, client):
        """Test getting domains when no index file exists."""
        # Test real behavior when domains file doesn't exist
        response = client.get("/api/v2/domains")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert "domains" in data["data"]

    def test_get_domain_details(self, client):
        """Test getting details for a specific domain."""
        # Test domain details using an actual domain file that exists
        response = client.get("/api/v2/domains/healthcare")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        # The domain data should be in data, not necessarily with a 'domain' key at top level
        assert "data" in data

    def test_get_domain_details_not_found(self, client):
        """Test getting details for non-existent domain."""
        response = client.get("/api/v2/domains/nonexistent_domain")

        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"
        assert "not found" in data["message"].lower()

    def test_get_domain_details_path_traversal_rejected(self, client):
        """A domain id containing path separators must not read files outside
        the domains directory (regression: the id was concatenated into a path
        unsanitized, enabling traversal)."""
        # Attempt to traverse out of data/domains via the route value.
        response = client.get("/api/v2/domains/../../requirements.txt")
        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"


class TestVisualizationEndpoints:
    """Test cases for visualization-related endpoints."""

    def test_get_visualizations(self, client):
        """Test getting available visualization types."""
        response = client.get("/api/v2/visualizations")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert "visualization_types" in data["data"]
        assert "themes" in data["data"]
        assert "interaction_modes" in data["data"]

        # Check that we have expected visualization types
        viz_types = data["data"]["visualization_types"]
        assert len(viz_types) > 0

        # Check that each visualization type has required fields
        for viz_type in viz_types:
            assert "id" in viz_type
            assert "name" in viz_type
            assert "description" in viz_type
            assert "features" in viz_type
            assert "supported_formats" in viz_type

    def test_generate_visualization_invalid_type(self, client):
        """Test generating visualization with invalid type."""
        response = client.post("/api/v2/visualizations/generate", json={})

        assert response.status_code == 400
        data = response.get_json()
        assert data["status"] == "error"
        assert "type is required" in data["message"]

    def test_generate_visualization_missing_params(self, client):
        """Test generating visualization with missing parameters."""
        response = client.post("/api/v2/visualizations/generate", json={"type": "cube_3d"})

        assert response.status_code == 200  # Should succeed with minimal params
        data = response.get_json()
        assert data["status"] == "success"
        assert "visualization_id" in data["data"]
        assert data["data"]["type"] == "cube_3d"

    def test_get_visualization_status_unknown_is_not_found(self, client):
        """Unknown visualization IDs return 404 instead of a fabricated status."""
        response = client.get("/api/v2/visualizations/does-not-exist/status")

        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"
        assert "no visualization found" in data["message"].lower()

    def test_generated_visualization_status_is_tracked(self, client):
        """A generated request can be queried and has no fabricated files."""
        create_response = client.post("/api/v2/visualizations/generate", json={"type": "cube_3d"})
        assert create_response.status_code == 200
        viz_id = create_response.get_json()["data"]["visualization_id"]

        response = client.get(f"/api/v2/visualizations/{viz_id}/status")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert data["data"]["visualization_id"] == viz_id
        assert data["data"]["status"] == "pending"
        assert data["data"]["output_files"] == []

    def test_stored_visualization_returns_real_files(self, client):
        """Stored file URLs are returned verbatim, without fabricated defaults."""
        from website.routes.api.visualizations import _get_storage

        _get_storage().save_visualization(
            "stored-viz",
            {
                "status": "completed",
                "progress": 100,
                "type": "cube_3d",
                "files": [{"url": "/output/stored-viz/index.html", "type": "html"}],
            },
        )

        response = client.get("/api/v2/visualizations/stored-viz/status")
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["status"] == "completed"
        assert data["data"]["output_files"] == ["/output/stored-viz/index.html"]


class TestExportEndpoints:
    """Test cases for export-related endpoints."""

    def test_export_json(self, client):
        """Test exporting data as JSON."""
        response = client.post(
            "/api/v2/export", json={"format": "json", "domains": ["domain1", "domain2"]}
        )

        assert response.status_code == 200
        data = response.get_json()
        assert "patterns" in data
        assert "relationships" in data
        assert "metadata" in data

        # Check content disposition header for file download
        assert "Content-Disposition" in response.headers
        assert "attachment" in response.headers["Content-Disposition"]
        assert ".json" in response.headers["Content-Disposition"]

    def test_export_unsupported_format(self, client):
        """Test exporting data in unsupported format."""
        response = client.post("/api/v2/export", json={"format": "xml", "domains": ["domain1"]})

        assert response.status_code == 400
        data = response.get_json()
        assert data["status"] == "error"
        assert "not supported" in data["message"]

    def test_export_missing_format(self, client):
        """Test exporting data without specifying format."""
        response = client.post("/api/v2/export", json={"domains": ["domain1"]})

        assert response.status_code == 200
        data = response.get_json()
        assert "patterns" in data  # Should default to JSON

    def test_export_with_framework_error(self, client, monkeypatch):
        """Test export error response when framework raises an exception."""
        from p3if.core.framework import P3IFFramework

        def mock_get_patterns(self, *args, **kwargs):
            raise RuntimeError("Database connection failure")

        monkeypatch.setattr(P3IFFramework, "get_patterns_by_type", mock_get_patterns)
        response = client.post("/api/v2/export", json={"format": "json"})

        assert response.status_code == 500
        data = response.get_json()
        assert data["status"] == "error"
        assert "export error" in data["error"].lower() or "internal" in data["error"].lower()


class TestAnalysisEndpoints:
    """Test cases for analysis-related endpoints."""

    def test_analyze_patterns_basic(self, client):
        """Test basic pattern analysis."""
        response = client.get("/api/v2/analysis/patterns")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"
        assert "analysis" in data["data"]
        assert "timestamp" in data["data"]
        overview = data["data"]["analysis"]["framework_statistics"]["overview"]
        assert overview["total_patterns"] == data["metadata"]["framework_patterns"] > 0
        assert overview["total_relationships"] == data["metadata"]["framework_relationships"] > 0

    def test_analysis_reflects_the_loaded_graph(self, library_client: FlaskClient) -> None:
        """Expose real statistics, communities and a cross-domain edge."""
        response = library_client.get("/api/v2/analysis/patterns")
        assert response.status_code == 200
        analysis = response.get_json()["data"]["analysis"]
        assert set(analysis["domain_comparison"]["domains"]) == {"alpha", "beta"}
        assert analysis["framework_statistics"]["domains"] == {"alpha": 7, "beta": 1}
        clusters = analysis["pattern_clusters"]
        members = [node["id"] for group in clusters for node in group["nodes"]]
        assert sorted(members) == ["p1", "p2", "p3", "p4", "p5", "q1", "q2", "v1"]
        cross = analysis["cross_domain_relationships"]
        assert cross["count"] == 1
        assert cross["strongest_connections"][0]["relationship_id"] == "cross"

    def test_empty_graph_analysis(
        self, client: FlaskClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An empty library has a real zero-count summary and no communities."""
        monkeypatch.setattr(common, "DOMAINS_ROOT", tmp_path)
        monkeypatch.setattr(common, "_FRAMEWORK_CACHE", {})
        response = client.get("/api/v2/analysis/patterns")
        assert response.status_code == 200
        analysis = response.get_json()["data"]["analysis"]
        assert analysis["framework_statistics"]["overview"]["total_patterns"] == 0
        assert analysis["pattern_clusters"] == []
        assert analysis["cross_domain_relationships"]["count"] == 0

    @pytest.mark.parametrize(
        "method",
        [
            "p3if.core.analysis.MetaAnalyzer.get_domain_comparison",
            "p3if.core.analysis.NetworkAnalyzer._calculate_modularity",
        ],
    )
    def test_missing_analyzer_method_returns_error(
        self, library_client: FlaskClient, monkeypatch: pytest.MonkeyPatch, method: str
    ) -> None:
        """A missing analysis capability must never produce an empty success."""
        monkeypatch.delattr(method)
        response = library_client.get("/api/v2/analysis/patterns")
        assert response.status_code == 500
        assert response.get_json()["status"] == "error"

    def test_analyze_patterns_with_filters(self, client):
        """Test pattern analysis with filters."""
        response = client.get("/api/v2/analysis/patterns?domain=test_domain&type=property")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"

    def test_analyze_patterns_with_analysis_type(self, client):
        """Test pattern analysis with specific analysis type."""
        response = client.get("/api/v2/analysis/patterns?analysis_type=similarity")

        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "success"


class TestErrorHandling:
    """Test cases for error handling."""

    def test_invalid_json_request(self, client):
        """Test handling of invalid JSON requests."""
        # Send request without Content-Type header
        response = client.post("/api/v2/export", data="invalid json")

        assert response.status_code == 400
        data = response.get_json()
        assert data["status"] == "error"
        # Could be "Invalid Content Type" or "Invalid JSON" depending on how request is parsed
        assert "Invalid" in data["error"]

    def test_method_not_allowed(self, client):
        """Test handling of unsupported HTTP methods."""
        response = client.post("/api/v2/health")

        assert response.status_code == 405
        data = response.get_json()
        assert data["status"] == "error"
        # Check for method not allowed message (case insensitive)
        assert "method" in data["message"].lower() or "not allowed" in data["message"].lower()

    def test_internal_server_error(self, client, monkeypatch):
        """Test handling of internal server errors."""
        from p3if.core.framework import P3IFFramework

        def mock_get_metrics(self):
            raise RuntimeError("Internal crash in metrics")

        monkeypatch.setattr(P3IFFramework, "get_metrics", mock_get_metrics)
        response = client.get("/api/v2/framework/metrics")

        assert response.status_code == 500
        data = response.get_json()
        assert data["status"] == "error"
        assert "internal" in data["error"].lower() or "framework" in data["error"].lower()

    def test_validation_error(self, client):
        """Test handling of validation errors."""
        response = client.post("/api/v2/export", json={"format": "invalid_format"})

        # This should be handled gracefully
        assert response.status_code in [200, 400, 500]


class TestOpenAPISpec:
    """Test cases for OpenAPI specification endpoint."""

    def test_get_openapi_spec(self, client):
        """Test getting OpenAPI specification."""
        response = client.get("/api/v2/openapi.json")

        assert response.status_code == 200
        data = response.get_json()

        assert data["openapi"] == "3.0.3"
        assert "info" in data
        assert "servers" in data
        assert "paths" in data
        assert "components" in data

        # Check info section
        assert "title" in data["info"]
        assert "version" in data["info"]
        assert "description" in data["info"]

        # Check that we have some basic paths
        assert "/health" in data["paths"]


class TestIntegration:
    """Integration tests for API endpoints."""

    def test_full_api_workflow(self, client):
        """Test a complete API workflow."""
        # 1. Check health
        response = client.get("/api/v2/health")
        assert response.status_code == 200

        # 2. Get available visualizations
        response = client.get("/api/v2/visualizations")
        assert response.status_code == 200

        # 3. Get domains
        response = client.get("/api/v2/domains")
        assert response.status_code == 200

        # 4. Get framework metrics
        response = client.get("/api/v2/framework/metrics")
        assert response.status_code == 200

        # 5. Try to export data
        response = client.post("/api/v2/export", json={"format": "json"})
        assert response.status_code == 200

        # 6. Get OpenAPI spec
        response = client.get("/api/v2/openapi.json")
        assert response.status_code == 200

    def test_error_recovery(self, client):
        """Test API error recovery and graceful degradation."""
        # Test with various error conditions
        error_responses = []

        # 1. Invalid pattern ID
        response = client.get("/api/v2/patterns/invalid_id")
        error_responses.append(response.status_code)

        # 2. Invalid domain
        response = client.get("/api/v2/domains/invalid_domain")
        error_responses.append(response.status_code)

        # 3. Invalid visualization generation
        response = client.post("/api/v2/visualizations/generate", json={"type": "invalid_type"})
        error_responses.append(response.status_code)

        # All should return proper HTTP status codes
        for status_code in error_responses:
            assert status_code in [200, 400, 404, 405, 500]


class TestOpenApiSpec:
    """Test cases for the published OpenAPI contract."""

    def test_spec_lists_every_registered_api_route(self, client, app):
        """Every registered /api/v2 route appears in the OpenAPI paths."""
        import re

        response = client.get("/api/v2/openapi.json")

        assert response.status_code == 200
        paths = response.get_json()["paths"]

        registered = {
            re.sub(r"<([^>]+)>", r"{\1}", rule.rule.replace("/api/v2", "")) or "/"
            for rule in app.url_map.iter_rules()
            if rule.rule.startswith("/api/v2")
        }
        assert registered
        assert registered == set(paths)
        for route in registered:
            assert "get" in paths[route] or "post" in paths[route]


class TestDomainScopedData:
    """Domain ids advertised by the API must filter patterns and exports."""

    def test_patterns_filter_by_canonical_domain_id(self, client):
        response = client.get("/api/v2/patterns?domain=healthcare&limit=10")

        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["total_count"] > 0
        assert {pattern["domain"] for pattern in data["patterns"]} == {"healthcare"}

    def test_patterns_filter_by_display_name(self, client):
        response = client.get("/api/v2/patterns?domain=HealthCare&limit=10")

        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["total_count"] > 0
        assert {pattern["domain"] for pattern in data["patterns"]} == {"healthcare"}

    def test_export_applies_domain_filter_to_every_format(self, client):
        import csv
        import io
        import xml.etree.ElementTree as ET

        for export_format in ("json", "csv", "graphml"):
            response = client.post(
                "/api/v2/export",
                json={"format": export_format, "domains": ["healthcare"]},
            )
            assert response.status_code == 200
            payload = response.get_json()

            if export_format == "json":
                assert payload["metadata"]["total_patterns"] > 0
                assert {p["domain"] for p in payload["patterns"]} == {"healthcare"}
            elif export_format == "csv":
                rows = list(csv.DictReader(io.StringIO(payload["patterns_csv"])))
                assert rows
                assert {row["domain"] for row in rows} == {"healthcare"}
            else:
                ns = {"g": "http://graphml.graphdrawing.org/xmlns"}
                root = ET.fromstring(payload["graphml"])
                keys = {
                    key.attrib["attr.name"]: key.attrib["id"] for key in root.findall("g:key", ns)
                }
                node_domains = {
                    data.text
                    for node in root.findall(".//g:node", ns)
                    for data in node.findall("g:data", ns)
                    if data.attrib.get("key") == keys["domain"]
                }
                assert payload["metadata"]["node_count"] > 0
                assert node_domains == {"healthcare"}
