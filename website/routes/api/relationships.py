"""
Relationship retrieval API routes.
"""
import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from .common import load_framework, API_BASE_URL, handle_api_errors

logger = logging.getLogger(__name__)
relationships_api_bp = Blueprint("api_relationships", __name__)


@relationships_api_bp.route(f"{API_BASE_URL}/relationships")
@handle_api_errors
def get_relationships():
    """Get all relationships with optional filtering."""
    try:
        framework = load_framework()

        fields = {
            key: request.args[key]
            for key in ("property_id", "process_id", "perspective_id")
            if request.args.get(key)
        }
        if request.args.get("type"):
            fields["relationship_type"] = request.args["type"]
        min_strength = request.args.get("min_strength", type=float)
        min_confidence = request.args.get("min_confidence", type=float)
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        # Visit the ID-keyed collection once, even when several axes match.
        filtered_relationships = []
        for rel in framework.get_all_relationships():
            if any(getattr(rel, key) != value for key, value in fields.items()):
                continue
            if min_strength is not None and rel.strength < min_strength:
                continue
            if min_confidence is not None and rel.confidence < min_confidence:
                continue
            filtered_relationships.append(rel)

        filters: dict[str, str | float] = dict(fields)
        if min_strength is not None:
            filters["min_strength"] = min_strength
        if min_confidence is not None:
            filters["min_confidence"] = min_confidence

        total_count = len(filtered_relationships)
        paginated_relationships = filtered_relationships[offset:offset + limit]

        return jsonify({
            "status": "success",
            "data": {
                "relationships": [
                    rel.model_dump(by_alias=True) for rel in paginated_relationships
                ],
                "total_count": total_count,
                "returned_count": len(paginated_relationships),
                "pagination": {
                    "offset": offset,
                    "limit": limit,
                    "has_more": offset + limit < total_count,
                },
            },
            "metadata": {
                "filters_applied": filters,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        })
    except Exception:
        logger.exception("Error retrieving relationships")
        return jsonify({
            "status": "error",
            "error": "Query Error",
            "message": "Error retrieving relationships",
            "status_code": 500,
        }), 500
