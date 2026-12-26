# Manuscript rendering — P3IF

The manuscript sources live in `docs/manuscript/`:

- Ordered sections listed in `config.yaml` `files`:
  `00_abstract.md`, `01_background.md`, `02_methods.md`, `03_results.md`,
  `04_discussion.md`, `99_references.md` — all placeholder-free.
- `config.yaml` — paper metadata (`title`, `subtitle`, `version: "2.5.0"`,
  author `P3IF Contributors`), publication repository, license `MIT`, render
  formats.
- `references.bib` — bibliography (RFC 8259, JSON).
- `AGENTS.md` — manuscript maintenance rules.
- Study receipts, manifests, and packet directories under `docs/manuscript/`
  document the preregistered studies and citation/navigation experiments;
  they are preserved and indexed in `../documentation-index.md`.

## Offline standard validate, render, and check

```bash
python -m pip install pyyaml
python scripts/render_manuscript.py --root . --formats md,html
python scripts/render_manuscript.py --root . --check
```

This validates that every listed section exists, is non-empty, stays inside
`docs/manuscript/`, and contains no `{{token}}`/`<<TOKEN>>` placeholder. It
writes `output/manuscript/_combined_manuscript.md`,
`output/manuscript/manuscript.html`, and deterministic
`output/manuscript/render_manifest.json` with SHA-256 digests; `--check`
verifies sources and outputs against the manifest. Output is ignored and never
hand-edited.

## Full scientific replay and pinned Template render

The existing recipe in [../manuscript/README.md](../manuscript/README.md)
(and [../manuscript-build.md](../manuscript-build.md)) runs the local
interchange replay (`python -m docs.reproduce_interchange`) and renders the
numbered article through the pinned docxology/template pipeline
(`stage_03_render.py`, `stage_04_validate.py`). It requires git, uv, Pandoc
with matching pandoc-crossref, and XeLaTeX, and creates a fresh worktree per
run. The replay measures the shipped ScienceResearch example (71 declared
relationships over 112,500 possible triple positions) and a controlled
revision of the synthetic intake graph; numbers in the manuscript come from
that replay.
