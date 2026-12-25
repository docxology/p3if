"""
OpenAPI 3.0 specification endpoint for P3IF API.
"""
from flask import Blueprint, jsonify
from .common import API_BASE_URL, API_VERSION

spec_api_bp = Blueprint("api_spec", __name__)


@spec_api_bp.route(f"{API_BASE_URL}/openapi.json")
def get_openapi_spec():
    """Return OpenAPI specification for this API."""
    spec = {
        "openapi": "3.0.3",
        "info": {
            "title": "P3IF Enhanced API",
            "description": "Modern RESTful API for the Properties, Processes, and Perspectives Inter-Framework",
            "version": API_VERSION,
            "contact": {
                "name": "P3IF Development Team",
                "url": "https://github.com/docxology/p3if",
            },
        },
        "servers": [
            {
                "url": "http://localhost:5000/api/v2",
                "description": "Development server",
            }
        ],
        "paths": {
            "/health": {
                "get": {
                    "summary": "Health Check",
                    "responses": {
                        "200": {
                            "description": "Service is healthy",
                        }
                    },
                }
            },
            "/domains": {
                "get": {
                    "summary": "List available domains",
                    "responses": {
                        "200": {"description": "Domains in the status/data envelope"}
                    },
                }
            },
            "/domains/{domain_id}": {
                "get": {
                    "summary": "Get detailed data for a domain",
                    "parameters": [
                        {
                            "name": "domain_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {"description": "Domain data"},
                        "404": {"description": "Domain not found"},
                    },
                }
            },
            "/patterns": {
                "get": {
                    "summary": "List patterns with optional filtering",
                    "parameters": [
                        {"name": "type", "in": "query", "schema": {"type": "string"}},
                        {
                            "name": "domain",
                            "in": "query",
                            "description": (
                                "Canonical lowercase domain id from GET /domains "
                                "(e.g. healthcare); display names are also accepted."
                            ),
                            "schema": {"type": "string"},
                        },
                        {"name": "tag", "in": "query", "schema": {"type": "string"}},
                        {"name": "search", "in": "query", "schema": {"type": "string"}},
                        {"name": "limit", "in": "query", "schema": {"type": "integer"}},
                        {"name": "offset", "in": "query", "schema": {"type": "integer"}},
                    ],
                    "responses": {
                        "200": {"description": "Pattern list in the status/data envelope"}
                    },
                }
            },
            "/patterns/{pattern_id}": {
                "get": {
                    "summary": "Get a pattern and its relationships",
                    "parameters": [
                        {
                            "name": "pattern_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {"description": "Pattern with relationships"},
                        "404": {"description": "Pattern not found"},
                    },
                }
            },
            "/relationships": {
                "get": {
                    "summary": "List relationships with optional filtering",
                    "parameters": [
                        {"name": "property_id", "in": "query", "schema": {"type": "string"}},
                        {"name": "process_id", "in": "query", "schema": {"type": "string"}},
                        {"name": "perspective_id", "in": "query", "schema": {"type": "string"}},
                        {"name": "type", "in": "query", "schema": {"type": "string"}},
                        {"name": "min_strength", "in": "query", "schema": {"type": "number"}},
                        {"name": "min_confidence", "in": "query", "schema": {"type": "number"}},
                        {"name": "limit", "in": "query", "schema": {"type": "integer"}},
                        {"name": "offset", "in": "query", "schema": {"type": "integer"}},
                    ],
                    "responses": {
                        "200": {"description": "Relationship list in the status/data envelope"}
                    },
                }
            },
            "/framework/metrics": {
                "get": {
                    "summary": "Get framework metrics",
                    "responses": {
                        "200": {"description": "Framework metrics"},
                    },
                }
            },
            "/framework/validate": {
                "get": {
                    "summary": "Validate framework consistency",
                    "responses": {
                        "200": {"description": "Validation result"},
                    },
                }
            },
            "/analysis/patterns": {
                "get": {
                    "summary": "Run pattern analysis",
                    "responses": {
                        "200": {"description": "Analysis results"},
                    },
                }
            },
            "/visualizations": {
                "get": {
                    "summary": "List visualization types and capabilities",
                    "responses": {
                        "200": {"description": "Visualization capabilities"},
                    },
                }
            },
            "/visualizations/generate": {
                "post": {
                    "summary": "Request visualization generation",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["type"],
                                    "properties": {"type": {"type": "string"}},
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {"description": "Visualization request accepted"},
                        "400": {"description": "Missing visualization type"},
                    },
                }
            },
            "/visualizations/{viz_id}/status": {
                "get": {
                    "summary": "Get visualization status",
                    "parameters": [
                        {
                            "name": "viz_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    ],
                    "responses": {
                        "200": {"description": "Visualization status"},
                        "404": {"description": "Visualization not found"},
                    },
                }
            },
            "/export": {
                "post": {
                    "summary": "Export framework data (json, csv, graphml)",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "format": {"type": "string"},
                                        "domains": {
                                            "type": "array",
                                            "description": (
                                                "Canonical lowercase domain ids from GET /domains; "
                                                "display names are also accepted."
                                            ),
                                            "items": {"type": "string"},
                                        },
                                        "include_relationships": {"type": "boolean"},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {"description": "Exported payload"},
                        "400": {"description": "Unsupported format"},
                    },
                }
            },
            "/openapi.json": {
                "get": {
                    "summary": "OpenAPI specification",
                    "responses": {
                        "200": {"description": "This OpenAPI document"},
                    },
                }
            },
        },
        "components": {
            "schemas": {
                "FrameworkMetrics": {
                    "type": "object",
                    "properties": {
                        "total_patterns": {"type": "integer"},
                        "total_relationships": {"type": "integer"},
                        "average_relationship_strength": {"type": "number"},
                        "average_confidence": {"type": "number"},
                        "domain_count": {"type": "integer"},
                        "pattern_types": {"type": "object"},
                        "relationship_types": {"type": "object"},
                        "orphaned_patterns": {"type": "integer"},
                        "deprecated_patterns": {"type": "integer"},
                        "validation_issues": {"type": "integer"},
                    },
                }
            }
        },
    }
    return jsonify(spec)
