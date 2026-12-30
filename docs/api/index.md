# P3IF API index

P3IF `2026.12.29` provides an in-process Python API and an offline interchange CLI.
The Flask portal has a separate [HTTP API reference](README.md).

## Python package

The following names are available directly from `p3if`:

| Names | Purpose |
| --- | --- |
| `P3IFFramework`, `P3IFCore`, `FrameworkBuilder` | Build and work with native frameworks. |
| `BasePattern`, `Property`, `Process`, `Perspective`, `Relationship`, `PatternType`, `PatternCollection` | Model patterns, relationships, and collections. |
| `CompositionEngine`, `FrameworkAdapter` | Compose frameworks. |
| `ThinOrchestrator`, `OrchestrationStep`, `OrchestratorType` | Define orchestration; also exported by `p3if.core`. |
| `ValidationEngine`, `ValidationRule`, `CacheManager`, `CacheStrategy` | Validate and cache native framework data. |
| `DomainManager`, `SyntheticDataGenerator`, `DomainData` | Load domain data and generate synthetic data. |

`CompositionalIndex` and `QueryPredicate` are exported by `p3if.core`, not
by `p3if`. The `p3if.orchestrators` package exports the pre-built
`CognitiveSecurityOrchestrator`, `FrameworkIntegrationOrchestrator`, and
`HealthcareDomainOrchestrator`.

## Manuscript tools

Use `p3if.manuscript.validate_manuscript` to check the configured sections,
`render_manuscript` for local output and `check_manuscript` to verify the
receipt. The [rendering guide](../guides/manuscript-rendering.md) describes
the `manuscript` extra for PyYAML, optional converters and offline CLI.

## Native files and versioned JSON snapshots

`p3if.data` exports `import_from_csv`, `export_to_csv`, `import_from_json`,
and `export_to_json`. CSV uses separate UTF-8 patterns and relationships
files. The importer accepts either file with or without a byte order mark.
The patterns file carries each perspective's `viewpoint`. Property and
process rows leave that column empty. An explicitly empty viewpoint stays
empty. Legacy files that omit the column use `"default"` for perspectives.
Both files preserve supplied nonempty IDs and generate missing IDs on
import. Empty relationship endpoints are absent. Each relationship must
connect at least two dimensions.

The `tags` column keeps its legacy comma-separated text. When any tag
contains a comma, the exporter adds a `tags_json` column. Affected rows
also store the exact tag list there as a JSON array of strings. Other rows
leave that cell empty. The importer checks that joining the array with
commas reproduces `tags` and rejects conflicting edits. Older readers
ignore the new column, so they can still split or reject comma-containing
tags. Legacy files cannot recover lost tag boundaries.

`DataExporter` and `export_to_graphml` are available from
`p3if.data.exporters`.

Native CSV and the grouped JSON written by `p3if.data.export_to_json` are
not the [versioned interchange format](../interchange.md). Use interchange
for validated snapshots with a declared framework identity, stable IDs, and
canonical JSON. `migrate_legacy` accepts supported legacy JSON shapes, not
CSV.

| Module | Snapshot API |
| --- | --- |
| `p3if.interchange` | `load_interchange(data)` validates UTF-8 JSON bytes and returns an `Interchange`; `InterchangeError` reports invalid input. `canonical_bytes`, `interchange_sha256`, and `interchange_schema` return canonical bytes, their SHA-256, and the v1 JSON Schema, respectively. |
| `p3if.interchange_native` | `interchange_from_framework(framework, identity)` exports a native framework with an explicit `FrameworkIdentity`. `framework_from_interchange(snapshot)` materializes it only if the native models can preserve the snapshot. `migrate_legacy(data, identity)` converts supported legacy JSON bytes without inferring missing fields. |
| `p3if.interchange_analysis` | `analyze_interchange(snapshot)` measures declared coverage; `compare_interchange(before, after)` compares declared changes by stable ID. |
| `p3if.interchange_audit` | `audit_interchange(before, after)` takes the original bytes of both snapshots to report exact-file and canonical hashes, change counts, and signed deltas. |
| `p3if.interchange_transition` | `transition_interchange(before, after)` reports coordinates for changed declarations across two validated snapshots. |

### Read a shipped snapshot

With P3IF installed, run this from the repository root. It reads the fixture
and prints a summary without writing files or starting the portal.

```python
from pathlib import Path

from p3if.interchange import load_interchange
from p3if.interchange_analysis import analyze_interchange

snapshot = load_interchange(Path("examples/interchange/framework-v1.json").read_bytes())
report = analyze_interchange(snapshot)
print(f"{report.framework_id}: {report.relationship_count} declared relationships")
print(f"Canonical SHA-256: {report.semantic_sha256}")
```

## Offline CLI

The installed `p3if` script calls `p3if.cli:main`; `python -m p3if` runs the
same CLI.

| Command | Result |
| --- | --- |
| `validate INPUT` | Validate the snapshot and print its canonical SHA-256 in a JSON result. |
| `inspect INPUT` | Summarize the declared graph. |
| `analyze INPUT` | Report sparse coverage and score presence. |
| `compare BEFORE AFTER` | Compare declarations by stable ID. |
| `audit BEFORE AFTER` | Bind exact input bytes to canonical identities and report changes. |
| `transition BEFORE AFTER` | Report the before and after coordinates of changes. |
| `canonicalize INPUT` | Emit deterministic interchange JSON. |
| `migrate INPUT --id ID --name NAME` | Convert supported legacy JSON; optionally set `--description`. |
| `roundtrip INPUT` | Check lossless native materialization and re-export, then emit canonical JSON. |
| `schema` | Emit the v1 JSON Schema without reading a snapshot. |

Inputs are local JSON files or `-` for standard input. For `compare`, `audit`,
and `transition`, use snapshots of the same framework and pass `-` for at
most one input. Commands write to standard output by default. Except for
`validate`, `-o` / `--output` can name a new file; existing files are not
overwritten. See the [interchange guide](../interchange.md) for the wire
contract and report semantics.

## Repository scripts and the portal

`docs.reproduce_interchange` is a repository module for reproducing the
manuscript's ScienceResearch census and controlled revision measurements.
`scripts/render_manuscript.py` is a repository script for manuscript
rendering. Neither is an installed `p3if` subcommand.

The Flask portal's `/api/v2` routes are implemented in
[`website/routes/api/`](../../website/routes/api/), not in the package CLI.
They expose the portal's domain data and services; the portal's download
endpoint is separate from the interchange CLI. See the
[HTTP reference](README.md) and the portal's `GET /api/v2/openapi.json` for
the HTTP contract. The local snapshot example above does not use the portal.
