"""
Common decorators and helpers for P3IF API routes.
"""
from __future__ import annotations

import json
import logging
from functools import wraps
from typing import Any, Callable
from flask import jsonify, request

from website.paths import DOMAINS_ROOT

logger = logging.getLogger(__name__)

API_VERSION = "v2"
API_BASE_URL = f"/{API_VERSION}"
API_AVAILABLE = True

_FRAMEWORK_CACHE: dict[tuple[tuple[str, int], ...], Any] = {}


def _domain_signature() -> tuple[tuple[str, int], ...]:
    """Fingerprint the domain library so the cached framework refreshes on change."""
    return tuple(
        (path.name, path.stat().st_mtime_ns)
        for path in sorted(DOMAINS_ROOT.glob("*.json"))
        if path.name not in {"index.json", "template_domain.json"}
    )


def load_framework() -> Any:
    """Build a P3IFFramework populated from the committed ``data/domains`` files.

    Returns a cached instance keyed by the domain files' modification times so
    repeated API requests do not re-parse the JSON library each time.
    """
    from p3if.core.framework import P3IFFramework
    from p3if.core.models import Perspective, Process, Property, Relationship

    signature = _domain_signature()
    cached = _FRAMEWORK_CACHE.get(signature)
    if cached is not None:
        return cached

    framework = P3IFFramework()
    pattern_types = (
        ("properties", Property),
        ("processes", Process),
        ("perspectives", Perspective),
    )

    for path in sorted(DOMAINS_ROOT.glob("*.json")):
        if path.name in {"index.json", "template_domain.json"}:
            continue
        try:
            domain_data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logger.warning("Skipping unreadable domain file %s", path.name)
            continue

        domain_name = domain_data.get("domain") or path.stem
        patterns = domain_data.get("patterns", {}) or {}
        for key, pattern_cls in pattern_types:
            for raw in patterns.get(key, []):
                if not isinstance(raw, dict):
                    continue
                name = raw.get("name")
                if not name:
                    continue
                fields: dict[str, Any] = {
                    "name": name,
                    "description": raw.get("description") or name,
                    "domain": raw.get("domain") or domain_name,
                }
                if raw.get("id"):
                    fields["id"] = raw["id"]
                if pattern_cls is Perspective:
                    fields["viewpoint"] = raw.get("viewpoint") or name
                try:
                    framework.add_pattern(pattern_cls(**fields))
                except Exception as exc:  # pragma: no cover - defensive on bad data
                    logger.warning("Skipping pattern %r in %s: %s", name, path.name, exc)

        for raw in domain_data.get("relationships", []):
            if not isinstance(raw, dict):
                continue
            fields = {
                "property_id": raw.get("property_id"),
                "process_id": raw.get("process_id"),
                "perspective_id": raw.get("perspective_id"),
                "strength": raw.get("strength", 0.5),
                "confidence": raw.get("confidence", 1.0),
            }
            if raw.get("id"):
                fields["id"] = raw["id"]
            try:
                framework.add_relationship(Relationship(**fields))
            except Exception as exc:  # pragma: no cover - defensive on bad data
                logger.warning("Skipping relationship in %s: %s", path.name, exc)

    _FRAMEWORK_CACHE.clear()
    _FRAMEWORK_CACHE[signature] = framework
    return framework


def handle_api_errors(f: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to handle API errors consistently."""
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            logger.warning(f"API validation error: {e}")
            return jsonify({
                "status": "error",
                "error": "Validation Error",
                "message": str(e),
                "status_code": 400
            }), 400
        except FileNotFoundError as e:
            logger.error(f"API file not found: {e}")
            return jsonify({
                "status": "error",
                "error": "Resource Not Found",
                "message": "The requested resource was not found",
                "status_code": 404
            }), 404
        except Exception as e:
            logger.error(f"API internal error: {e}")
            return jsonify({
                "status": "error",
                "error": "Internal Server Error",
                "message": "An unexpected error occurred",
                "status_code": 500
            }), 500
    return wrapper


def validate_json(f: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator to validate JSON request data."""
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            if not request.is_json:
                return jsonify({
                    "status": "error",
                    "error": "Invalid Content Type",
                    "message": "Request must have Content-Type: application/json",
                    "status_code": 400
                }), 400
            return f(*args, **kwargs)
        except Exception:
            return jsonify({
                "status": "error",
                "error": "Invalid JSON",
                "message": "Request contains invalid JSON",
                "status_code": 400
            }), 400
    return wrapper
