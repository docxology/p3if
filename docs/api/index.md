# API index — P3IF

Version `2.5.0`. Curated index of the Python package API, console/CLI entry
points, and web JSON API. The existing detailed web API reference lives in
[README.md](README.md); the P3IF source of truth is `src/p3if/`.

## Python package (`import p3if`)

Root exports in `src/p3if/__init__.py` (`__version__ = "2.5.0"`):

| Symbol | Location | Summary |
| --- | --- | --- |
| `P3IFFramework`, `P3IFCore` | `p3if` / `p3if.core` | Framework facade and core storage/validation engine; supports `add_pattern`, `add_relationship`, and async variants. |
| `FrameworkBuilder` | `p3if.core` | Builder for composing a framework from properties, processes, and perspectives. |
| `BasePattern`, `Property`, `Process`, `Perspective`, `Relationship` | `p3if.core` / `p3if.core.models` | Typed Pydantic pattern and relationship models. |
| `PatternType`, `PatternCollection` | `p3if.core` | Pattern type enum and collection helpers. |
| `CompositionEngine`, `FrameworkAdapter`, `ThinOrchestrator`, `OrchestrationStep`, `OrchestratorType` | `p3if.core` / `p3if.orchestrators` | Cross-framework composition and orchestration. |
| `ValidationEngine`, `ValidationRule`, `CacheManager`, `CacheStrategy` | `p3if.core` | Validation rules and caching strategies. |
| `DomainManager`, `SyntheticDataGenerator`, `DomainData` | `p3if.data` | Domain loading, synthetic data generation, and domain data records. |

## Interchange and analysis modules (`src/p3if/`)

| Module | Public surface / purpose |
| --- | --- |
| `p3if.interchange` | `Interchange`, `FrameworkIdentity`, `InterchangeError`, `interchange_schema`, `load_interchange`, `canonical_bytes`, `interchange_sha256`, `MAX_BYTES`: versioned JSON snapshot contract. |
| `p3if.interchange_analysis` | `analyze_interchange`, `compare_interchange`: sparse axis/coordinate coverage and field-change/relationship-rewire comparison. |
| `p3if.interchange_audit` | `audit_interchange`: binds exact file bytes and canonical identities; stable-ID change counts and signed structural deltas. |
| `p3if.interchange_transition` | `transition_interchange`: sparse before/after coordinates for declared changes. |
| `p3if.interchange_native` | `framework_from_interchange`, `migrate_legacy`: native round-trips and legacy migration. |
| `p3if.cli` | `main(argv)` console script `p3if` (offline `validate`, `inspect`, `canonicalize`, `migrate`, `analyze`, `compare`, `audit`, `transition` commands). |
| `p3if.core.models` | `Property`, `Process`, `Perspective`, `Relationship` models used across tests and interchange. |
| `p3if.visualization`, `p3if.utils` | 3D/interactive visualizers, plotting helpers, and shared utilities. |

## Console entry points

| Entry point | Usage |
| --- | --- |
| `p3if` (`p3if.cli:main`) | Installed script from `[project.scripts]`; `python -m p3if` also works (`src/p3if/__main__.py`). Offline interchange validation/analysis commands. |
| `p3if` web portal API v2 | Flask blueprints in `website/routes/api/`; see [README.md](README.md) for endpoints (`GET /health`, domains, framework, patterns, relationships, analysis, visualizations, export, `GET /api/v2/openapi.json`). |
| `docs.reproduce_interchange` | `python -m docs.reproduce_interchange` reproduces the manuscript's ScienceResearch census and controlled revision measurements. |

## Standard tooling added for compliance

| Script / test | Role |
| --- | --- |
| `scripts/render_manuscript.py` | Offline validate/render/check of the six manuscript sections listed in `docs/manuscript/config.yaml`, writing deterministic manifest digests under `output/manuscript/`. |
| `scripts/check_versioning.py` | Checks version `2.5.0` across `pyproject.toml`, `src/p3if/__init__.py`, `CITATION.cff`, and root `CHANGELOG.md`. |
| `tests/unit/test_repository_standard.py` | Standard-library contract tests for docs, manuscript sections, versions, README, license, and CONTRIBUTING pointer. |
