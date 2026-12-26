# P3IF methods

The [interchange methods note](../studies/METHODS.md) defines the measurements and provides commands to reproduce a domain-library census and a controlled revision comparison. The [ScienceResearch editorial audit](../studies/scienceresearch-audit.md) applies those methods to a public worked case and proposes a reviewer study.

The [reviewer study preregistration](../studies/reviewer-study-preregistration.md) freezes the cases and scoring rules and separates the technical pilot from the planned human study.


The [technical reviewer pilot](../studies/reviewer-study-pilot.md) reports the two-domain crossover and provides the raw submissions and reproducible scores. [Archived pilot artifacts](reviewer-study-pilot/README.md)

The [held-out conformance follow-up](../studies/held-out-conformance.md) verifies compound changes, transport identity, and exact citations across 16 new snapshot pairs. Its [registration](../studies/held-out-preregistration.md) and receipts let readers reproduce the technical checks.

The [masked held-out model comparison](../studies/held-out-reviewer.md) archives four independent model submissions, the packet inventory, and the matched results for P3IF audit and transition versus a stable-ID diff. [Archived held-out reviewer artifacts](held-out-reviewer/README.md)

The [citation accuracy and review effort comparison](../studies/citation-effort-results.md) publishes four masked model sessions on new revisions, their raw reader logs, and exact reproduction commands. [Archived citation-effort artifacts](citation-effort/README.md)

The [source navigation ablation](../studies/navigation-ablation-results.md) isolates the navigation array on fresh held-out revisions and publishes exact citation scores, measured reader effort, and live FOLIO verification. [Archived navigation-ablation artifacts](navigation-ablation/README.md)

## Standard layout and offline validation

`docs/manuscript/config.yaml` lists the six ordered sections in `files`
(`00_abstract.md`, `01_background.md`, `02_methods.md`, `03_results.md`,
`04_discussion.md`, `99_references.md`); all are placeholder-free and
`references.bib` holds the bibliography. The existing replay + pinned Template
recipe above remains the full scientific build. For the repository-standard
offline validate/render/check with deterministic manifest digests under the
ignored `output/manuscript/` directory, run from the repository root:

```sh
python -m pip install pyyaml
python scripts/render_manuscript.py --root . --formats md,html
python scripts/render_manuscript.py --root . --check
python scripts/check_versioning.py
```

## Render the manuscript

Use Git, uv, Pandoc with matching pandoc-crossref, and XeLaTeX. The local
replay measures the shipped ScienceResearch example and a controlled
revision of the synthetic intake graph. It produces the measurements consumed
by the numbered article. The study reports and preregistrations
remain available at the links above.

Run this from the P3IF checkout. Set `template_dir` to the absolute path of a
separate Template checkout. Each run creates a fresh P3IF worktree so the
migration can create `output/data/science-snapshot.json` and preserve the
evidence from earlier runs.

```sh
(
  set -eu
  template_dir=/absolute/path/to/template
  git -C "$template_dir" switch --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
  mkdir -p "$template_dir/projects/working"
  project_dir=$(mktemp -d "$template_dir/projects/working/p3if-XXXXXXXX")
  project_name=${project_dir##*/}
  git worktree add --detach "$project_dir" HEAD
  (
    cd "$project_dir"
    uv sync --locked --no-dev --python 3.14
    uv run --no-sync --python 3.14 python -m docs.reproduce_interchange
  )
  cd "$template_dir"
  uv sync --locked --no-dev --python 3.14
  uv run --no-sync --python 3.14 python "${template_dir}/scripts/pipeline/stage_03_render.py" --project "working/$project_name"
  uv run --no-sync --python 3.14 python "${template_dir}/scripts/pipeline/stage_04_validate.py" --project "working/$project_name"
  printf '\nOutput directory\n%s\n' "$project_dir/output"
)
```

In the printed output directory, open `pdf/<project-name>_combined.pdf` or
`web/index.html`. The generated figure, JSON measurements, and validation
receipts are under `figures/`, `data/`, and `reports/`, respectively.
[Template prerequisites](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/RUN_GUIDE.md)
