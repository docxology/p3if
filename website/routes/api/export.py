"""
Export endpoints for P3IF data in JSON, CSV, and GraphML formats.
"""
import logging
import io
import csv
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
import networkx as nx
from .common import (
    load_framework,
    canonical_domain_id,
    API_BASE_URL,
    API_AVAILABLE,
    handle_api_errors,
    validate_json,
)

logger = logging.getLogger(__name__)
export_api_bp = Blueprint("api_export", __name__)


def _select_patterns(framework, domain_keys):
    """Return patterns for the selected domains (all patterns when empty)."""
    if not domain_keys:
        patterns = []
        for pattern_type in ["property", "process", "perspective"]:
            patterns.extend(framework.get_patterns_by_type(pattern_type))
        return patterns

    selected = {}
    for domain_key in domain_keys:
        for pattern in framework.get_patterns_by_domain(domain_key):
            selected[pattern.id] = pattern
    return list(selected.values())


def _select_relationships(framework, patterns, include_relationships):
    """Return relationships touching the selected patterns."""
    if not include_relationships:
        return []
    if patterns is None:
        return list(framework.get_all_relationships())
    pattern_ids = {pattern.id for pattern in patterns}
    return [
        rel
        for rel in framework.get_all_relationships()
        if any(pid in pattern_ids for pid in rel.get_connected_patterns())
    ]


@export_api_bp.route(f"{API_BASE_URL}/export", methods=["POST"])
@handle_api_errors
@validate_json
def export_data():
    """Export framework data in various formats."""
    if not API_AVAILABLE:
        return jsonify({
            "status": "error",
            "message": "P3IF API not available",
        }), 503

    try:
        params = request.get_json() or {}
        export_format = params.get("format", "json")
        domains = params.get("domains", [])
        include_relationships = params.get("include_relationships", True)

        domain_keys = (
            [canonical_domain_id(domain) for domain in domains] if domains else []
        )
        framework = load_framework(domain_keys or None)
        patterns = _select_patterns(framework, domain_keys)
        relationships = _select_relationships(framework, patterns, include_relationships)

        if export_format.lower() == "json":
            export_data_dict = {
                "patterns": [p.model_dump(by_alias=True) for p in patterns],
                "relationships": [r.model_dump(by_alias=True) for r in relationships],
                "metadata": {
                    "exported_at": datetime.now(timezone.utc).isoformat(),
                    "export_format": "json",
                    "domains": domain_keys,
                    "total_patterns": len(patterns),
                    "total_relationships": len(relationships),
                },
            }

            response = jsonify(export_data_dict)
            response.headers["Content-Disposition"] = (
                f'attachment; filename=p3if_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            )
            return response

        elif export_format.lower() == "csv":
            patterns_output = io.StringIO()
            patterns_writer = csv.writer(patterns_output)
            patterns_writer.writerow(["id", "type", "name", "description", "domain", "tags"])

            for pattern in patterns:
                tags_str = ",".join(pattern.tags) if pattern.tags else ""
                pattern_type = getattr(pattern.type, "value", str(pattern.type))
                patterns_writer.writerow([
                    pattern.id,
                    pattern_type,
                    pattern.name,
                    pattern.description,
                    pattern.domain or "",
                    tags_str,
                ])

            relationships_output = io.StringIO()
            relationships_writer = csv.writer(relationships_output)
            relationships_writer.writerow([
                "id", "property_id", "process_id", "perspective_id", "strength", "confidence"
            ])

            for rel in relationships:
                relationships_writer.writerow([
                    rel.id,
                    rel.property_id or "",
                    rel.process_id or "",
                    rel.perspective_id or "",
                    rel.strength,
                    rel.confidence,
                ])

            response_data = {
                "patterns_csv": patterns_output.getvalue(),
                "relationships_csv": relationships_output.getvalue(),
                "metadata": {
                    "exported_at": datetime.now(timezone.utc).isoformat(),
                    "export_format": "csv",
                    "domains": domain_keys,
                    "total_patterns": len(patterns),
                    "total_relationships": len(relationships),
                },
            }

            response = jsonify(response_data)
            response.headers["Content-Disposition"] = (
                f'attachment; filename=p3if_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            )
            return response

        elif export_format.lower() == "graphml":
            G = nx.Graph()

            for pattern in patterns:
                pattern_type = getattr(pattern.type, "value", str(pattern.type))
                G.add_node(
                    pattern.id,
                    type=pattern_type,
                    name=pattern.name,
                    description=pattern.description or "",
                    domain=pattern.domain or "",
                    tags=",".join(pattern.tags) if pattern.tags else "",
                )

            for rel in relationships:
                connected = []
                if rel.property_id:
                    connected.append(rel.property_id)
                if rel.process_id:
                    connected.append(rel.process_id)
                if rel.perspective_id:
                    connected.append(rel.perspective_id)

                for i in range(len(connected)):
                    for j in range(i + 1, len(connected)):
                        G.add_edge(
                            connected[i],
                            connected[j],
                            rel_id=rel.id,
                            strength=rel.strength,
                            confidence=rel.confidence,
                        )

            graphml_output = io.BytesIO()
            nx.write_graphml(G, graphml_output)
            graphml_str = graphml_output.getvalue().decode("utf-8")

            response_data = {
                "graphml": graphml_str,
                "metadata": {
                    "exported_at": datetime.now(timezone.utc).isoformat(),
                    "export_format": "graphml",
                    "domains": domain_keys,
                    "node_count": G.number_of_nodes(),
                    "edge_count": G.number_of_edges(),
                    "total_patterns": len(patterns),
                    "total_relationships": len(relationships),
                },
            }

            response = jsonify(response_data)
            response.headers["Content-Disposition"] = (
                f'attachment; filename=p3if_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.graphml.json'
            )
            return response

        return jsonify({
            "status": "error",
            "error": "Unsupported Format",
            "message": f"Export format '{export_format}' is not supported",
            "supported_formats": ["json", "csv", "graphml"],
            "status_code": 400,
        }), 400

    except Exception:
        logger.exception("Error exporting data")
        return jsonify({
            "status": "error",
            "error": "Export Error",
            "message": "Error exporting data",
            "status_code": 500,
        }), 500
