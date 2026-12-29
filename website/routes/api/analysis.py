"""
Pattern analysis API routes.
"""
import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify
from .common import load_framework, API_BASE_URL, handle_api_errors

logger = logging.getLogger(__name__)
analysis_api_bp = Blueprint("api_analysis", __name__)


@analysis_api_bp.route(f"{API_BASE_URL}/analysis/patterns")
@handle_api_errors
def analyze_patterns():
    """Perform comprehensive pattern analysis."""
    try:
        from p3if.core.analysis import MetaAnalyzer, NetworkAnalyzer

        framework = load_framework()
        analyzer = MetaAnalyzer(framework)
        statistics = framework.get_summary_statistics()
        clusters = NetworkAnalyzer(framework).get_communities(algorithm="label_propagation")
        # NetworkAnalyzer reports an empty list on detection failure. Even
        # isolated nodes belong to a community under label propagation.
        if statistics["overview"]["total_patterns"] and not clusters["communities"]:
            raise RuntimeError("Community detection failed for a nonempty framework")
        analysis_results = {
            "domain_comparison": analyzer.get_domain_comparison(),
            "framework_statistics": statistics,
            "pattern_clusters": clusters["communities"],
            "cross_domain_relationships": analyzer.get_cross_domain_relationships(),
        }

        return jsonify({
            "status": "success",
            "message": "Pattern analysis completed successfully",
            "data": {
                "analysis": analysis_results,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            "metadata": {
                "analyzed_at": datetime.now(timezone.utc).isoformat(),
                "framework_patterns": statistics["overview"]["total_patterns"],
                "framework_relationships": statistics["overview"]["total_relationships"],
                "analysis_version": "2.0",
            },
        })
    except Exception:
        logger.exception("Error performing pattern analysis")
        return jsonify({
            "status": "error",
            "error": "Analysis Error",
            "message": "Error performing pattern analysis",
            "status_code": 500,
        }), 500
