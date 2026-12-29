"""
Common decorators and helpers for P3IF API routes.
"""
from __future__ import annotations

import json
import logging
import re
from functools import wraps
from typing import Any, Callable, Iterable
from flask import jsonify, request

from website.paths import DOMAINS_ROOT

logger = logging.getLogger(__name__)

API_VERSION = "v2"
API_BASE_URL = f"/{API_VERSION}"
API_AVAILABLE = True

_FRAMEWORK_CACHE: dict[tuple[tuple[tuple[str, int], ...], tuple[str, ...] | None], Any] = {}
_INDEX_ALIASES: dict[str, str] | None = None


def _normalize_domain_key(value: str) -> str:
    """Normalize a domain id or display name for case-insensitive matching."""
    return re.sub(r"[\s-]+", "_", value.strip().lower())


def _load_index_aliases() -> dict[str, str]:
    """Map normalized domain ids and display names to canonical file stems."""
    index_path = DOMAINS_ROOT / "index.json"
    aliases: dict[str, str] = {}
    if not index_path.exists():
        return aliases
    try:
        domain_index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return aliases
    for entry in domain_index.get("domains", []):
        if not isinstance(entry, dict):
            continue
        canonical = str(entry.get("id") or "").strip().lower()
        if not canonical:
            continue
        aliases[_normalize_domain_key(canonical)] = canonical
        for key in ("name", "file"):
            value = entry.get(key)
            if isinstance(value, str) and value:
                if key == "file" and value.endswith(".json"):
                    value = value[: -len(".json")]
                aliases[_normalize_domain_key(value)] = canonical
    return aliases


def canonical_domain_id(value: str) -> str:
    """Return the canonical lowercase domain id for an id or display name."""
    global _INDEX_ALIASES
    normalized = _normalize_domain_key(value)
    if _INDEX_ALIASES is None:
        _INDEX_ALIASES = _load_index_aliases()
    if normalized in _INDEX_ALIASES:
        return _INDEX_ALIASES[normalized]
    if (DOMAINS_ROOT / f"{normalized}.json").exists():
        return normalized
    return normalized


def _domain_signature() -> tuple[tuple[str, int], ...]:
    """Fingerprint the domain library so the cached framework refreshes on change."""
    return tuple(
        (path.name, path.stat().st_mtime_ns)
        for path in sorted(DOMAINS_ROOT.glob("*.json"))
        if path.name not in {"index.json", "template_domain.json"}
    )


def load_framework(domain_ids: Iterable[str] | None = None) -> Any:
    """Build a P3IFFramework populated from the committed ``data/domains`` files.

    Args:
        domain_ids: Optional domain ids to include. When omitted, every domain
            in the committed library is loaded.

    Returns:
        A cached framework keyed by file fingerprints and selected domains so
        repeated API requests do not re-parse the JSON library each time.
    """
    from p3if.core.framework import P3IFFramework
    from p3if.core.models import Perspective, Process, Property, Relationship

    signature = _domain_signature()
    selected: tuple[str, ...] | None = None
    if domain_ids is not None:
        selected = tuple(sorted({canonical_domain_id(domain) for domain in domain_ids}))

    cache_key = (signature, selected)
    cached = _FRAMEWORK_CACHE.get(cache_key)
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
        canonical_id = path.stem.lower()
        if selected is not None and canonical_id not in selected:
            continue
        try:
            domain_data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logger.warning("Skipping unreadable domain file %s", path.name)
            continue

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
                    "domain": canonical_id,
                    "tags": raw.get("tags") or [],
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
                "relationship_type": raw.get("relationship_type", "general"),
                "strength": raw.get("strength", 0.5),
                "confidence": raw.get("confidence", 1.0),
            }
            if raw.get("id"):
                fields["id"] = raw["id"]
            try:
                framework.add_relationship(Relationship(**fields))
            except Exception as exc:  # pragma: no cover - defensive on bad data
                logger.warning("Skipping relationship in %s: %s", path.name, exc)

    for key in [key for key in _FRAMEWORK_CACHE if key[0] != signature]:
        del _FRAMEWORK_CACHE[key]
    _FRAMEWORK_CACHE[cache_key] = framework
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
