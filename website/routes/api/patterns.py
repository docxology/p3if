"""
Pattern retrieval API routes.
"""
import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from .common import load_framework, canonical_domain_id, API_BASE_URL, handle_api_errors

logger = logging.getLogger(__name__)
patterns_api_bp = Blueprint("api_patterns", __name__)


@patterns_api_bp.route(f"{API_BASE_URL}/patterns")
@handle_api_errors
def get_patterns():
    """Get all patterns with optional filtering."""
    try:
        framework = load_framework()

        filters = {
            key: request.args[key]
            for key in ("type", "domain", "tag", "search")
            if request.args.get(key)
        }
        limit = request.args.get("limit", 100, type=int)
        offset = request.args.get("offset", 0, type=int)

        if "search" in filters:
            # The framework normally caps search results. Page only after filtering.
            patterns = framework.search_patterns(filters["search"], limit=len(framework))
        elif filters:
            patterns = framework.get_all_patterns()
        else:
            # Preserve the unfiltered listing's grouping by pattern type.
            patterns = framework.get_pattern_collection().all_patterns()

        if "type" in filters:
            patterns = [pattern for pattern in patterns if pattern.type == filters["type"]]
        if "domain" in filters:
            domain = canonical_domain_id(filters["domain"])
            patterns = [pattern for pattern in patterns if pattern.domain == domain]
        if "tag" in filters:
            tag = filters["tag"].lower()
            patterns = [pattern for pattern in patterns if tag in pattern.tags]

        total_count = len(patterns)
        paginated_patterns = patterns[offset:offset + limit]

        return jsonify({
            "status": "success",
            "data": {
                "patterns": [pattern.model_dump(by_alias=True) for pattern in paginated_patterns],
                "total_count": total_count,
                "returned_count": len(paginated_patterns),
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
        logger.exception("Error retrieving patterns")
        return jsonify({
            "status": "error",
            "error": "Query Error",
            "message": "Error retrieving patterns",
            "status_code": 500,
        }), 500


@patterns_api_bp.route(f"{API_BASE_URL}/patterns/<pattern_id>")
@handle_api_errors
def get_pattern(pattern_id: str):
    """Get a specific pattern by ID."""
    try:
        framework = load_framework()
        pattern = framework.get_pattern(pattern_id)

        if not pattern:
            return jsonify({
                "status": "error",
                "error": "Pattern Not Found",
                "message": f"Pattern with ID '{pattern_id}' not found",
                "status_code": 404,
            }), 404

        relationships = framework.get_relationships_by_pattern(pattern_id)

        return jsonify({
            "status": "success",
            "data": {
                "pattern": pattern.model_dump(by_alias=True),
                "relationships": [rel.model_dump(by_alias=True) for rel in relationships],
            },
            "metadata": {
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        })
    except Exception:
        logger.exception("Error retrieving pattern")
        return jsonify({
            "status": "error",
            "error": "Retrieval Error",
            "message": "Error retrieving pattern",
            "status_code": 500,
        }), 500
