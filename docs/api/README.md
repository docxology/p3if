# P3IF API Reference

The P3IF web portal exposes a small JSON API (v2) implemented by the Flask
blueprints in [`website/routes/api/`](../../website/routes/api/). This document
describes the endpoints that actually exist. The implemented route definitions
are the source of truth; the published contract is also available at runtime
from `GET /api/v2/openapi.json`.

## Base URL

```
http://localhost:5000/api/v2
```

## Authentication and network exposure

There is **no authentication**. The API is an unauthenticated local read layer
and must not be exposed as a public surface. The development server binds to
loopback (`127.0.0.1`) by default; set `P3IF_HOST` to opt in to another
interface and `P3IF_CORS_ORIGINS` (comma-separated) to change the CORS
allow-list. `FLASK_SECRET_KEY` should be set for the HTML portal's session
cookie; when unset, the portal generates an ephemeral per-process key.

## Response envelope

Successful JSON endpoints return:

```json
{
  "status": "success",
  "data": {},
  "metadata": {}
}
```

`data` and `metadata` are endpoint-specific. Errors return:

```json
{
  "status": "error",
  "error": "Error Name",
  "message": "Human-readable explanation",
  "status_code": 404
}
```

The health endpoint is the exception and returns `{"status": "healthy", ...}`.

## Endpoints

### Health

```http
GET /health
```

Returns `{"status": "healthy", "timestamp", "version", "service"}`.

### Domains

```http
GET /domains
GET /domains/{domain_id}
```

- `GET /domains` lists the domains registered in `data/domains/index.json`
  (falling back to scanning the domain files) inside
  `data.domains` / `data.total`.
- `GET /domains/{domain_id}` returns the raw domain JSON under `data`, with an
  added `_metadata` block. Unknown or traversing IDs return `404`.

### Patterns

```http
GET /patterns
GET /patterns/{pattern_id}
```

- `GET /patterns` returns patterns loaded from the committed `data/domains/`
  library. Query parameters: `type`, `domain`, `tag`, `search`, `limit`
  (default 100), `offset` (default 0). Response `data` contains `patterns`,
  `total_count`, `returned_count`, and `pagination`. The `domain` filter uses
  the canonical lowercase ids returned by `GET /domains` (for example
  `healthcare`). Display names such as `HealthCare` are normalized. All supplied
  filters must match. Tags match case-insensitively, and `search` checks the
  name, description and tags. For example, `?type=property&domain=healthcare&search=dna`
  searches only healthcare properties. `total_count` covers all matches before
  applying `offset` and `limit`.
- `GET /patterns/{pattern_id}` returns `data.pattern` and its
  `data.relationships`; unknown IDs return `404`.

### Relationships

```http
GET /relationships
```

Query parameters: `property_id`, `process_id`, `perspective_id`, `type`,
`min_strength`, `min_confidence`, `limit` (default 100), `offset` (default 0).
Each ID must match its named axis. The relationship type and both inclusive
minimums apply alongside the IDs. Each matching relationship counts once
before pagination, including when multiple axes match. Response `data` contains
`relationships`, `total_count`, `returned_count` and `pagination`. Both listing
endpoints report only active filters in `metadata.filters_applied`. The
relationship endpoint reports `type` as `relationship_type`.

### Framework

```http
GET /framework/metrics
GET /framework/validate
```

- `/framework/metrics` returns counts, averages, and validation counters for the
  committed domain library.
- `/framework/validate` returns `is_valid`, `issues`, `warnings`, and
  `recommendations`.

### Analysis

```http
GET /analysis/patterns
```

Returns `data.analysis` (`domain_comparison`, `framework_statistics`,
`pattern_clusters`, `cross_domain_relationships`) and `data.timestamp`.
`framework_statistics.overview` includes graph totals. `pattern_clusters`
lists communities found by label propagation, each with `id`, `size` and
`nodes`. The cross-domain summary reports a count, domain pairs and the
strongest connections. Analysis failures return HTTP 500.

### Visualizations

```http
GET  /visualizations
POST /visualizations/generate
GET  /visualizations/{viz_id}/status
```

- `GET /visualizations` lists the supported visualization types, themes, and
  interaction modes.
- `POST /visualizations/generate` requires a JSON body with `type`. It records a
  pending request and returns the generated `visualization_id`.
- `GET /visualizations/{viz_id}/status` returns the stored status and only the
  file URLs that were recorded for that visualization. Unknown IDs return `404`.

### Export

```http
POST /export
```

Request body (JSON):

```json
{
  "format": "json",
  "domains": ["healthcare"],
  "include_relationships": true
}
```

Supported formats: `json`, `csv`, `graphml`. `domains` accepts the canonical
lowercase ids returned by `GET /domains` (for example `healthcare`) and is
applied to patterns and relationships in every format. The response sets a
`Content-Disposition` header for download. Unsupported formats return `400`.

### OpenAPI

```http
GET /openapi.json
```

Returns the OpenAPI 3.0 document describing the registered API routes.

## Common status codes

- `200` — success
- `400` — invalid parameters or request body
- `404` — resource not found
- `500` — server error

## In-process Python usage

```python
from p3if import P3IFFramework, Property

framework = P3IFFramework()
framework.add_pattern(Property(name="Data Integrity", domain="cybersecurity"))

import requests

domains = requests.get("http://localhost:5000/api/v2/domains").json()
patterns = requests.get("http://localhost:5000/api/v2/patterns").json()
```

## Support

- Issues: [https://github.com/docxology/p3if/issues](https://github.com/docxology/p3if/issues)
