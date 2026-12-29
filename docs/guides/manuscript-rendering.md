# Manuscript rendering — P3IF

## Render and check an offline preview

Run these commands from the repository root. The locked development
environment includes PyYAML for both rendering and the renderer tests.

```bash
uv sync --locked
uv run --no-sync python scripts/render_manuscript.py --root . --formats md,html
uv run --no-sync python scripts/render_manuscript.py --root . --check
```

For a minimal preview, install `PyYAML` in a separate environment and run
the two `python` commands there without the `uv run --no-sync` prefix.
For the installed `p3if.manuscript` API, select the `manuscript` extra
(`python -m pip install '.[manuscript]'` from the checkout) and pass the
checkout containing the manuscript sources as `root`. The wheel contains
the renderer. The article and script live in the checkout.

The default is `md,html`. Omitting `--formats` gives the same preview, even
when XeLaTeX is installed. Use `--validate-only` to check the source metadata,
section paths, file contents and placeholders without producing artifacts.
The renderer runs offline and leaves the scientific replay to the author.

The [configuration](../manuscript/config.yaml) orders the six sections from
`00_abstract.md` through `99_references.md`. The renderer always writes
`_combined_manuscript.md` in that order. The default preview also writes
`manuscript.html` and a SHA-256 receipt named `render_manifest.json` under
the ignored `output/manuscript/` directory. To use a different directory,
pass the same `--output-dir PATH` when rendering and checking. Use an
explicit path if a symlink redirects the default output directory.

Without Pandoc, the built-in HTML preview escapes text, links to available
local figures and leaves citation keys visible. Install Pandoc with
`--sandbox` and `--citeproc` support to resolve citations from the local
[bibliography](../manuscript/references.bib). Pandoc receives the bytes of
available figures as embedded images. Unknown citations fail the render.

Use inline images such as
`![Declared coverage](../../output/figures/declared-coverage.png){#fig:coverage}`.
Paths resolve from each section and must stay inside the checkout. Remote
images, reference-style images and attributes other than an optional image
ID are rejected. If the replay figure is missing, the HTML preview includes
a notice. Regenerate the figure and rerender to include it.

## Request a PDF

Add `pdf` explicitly to include a PDF alongside Markdown and HTML.

```bash
python scripts/render_manuscript.py --root . --formats md,html,pdf
python scripts/render_manuscript.py --root . --check
```

When Pandoc or XeLaTeX is unavailable, the receipt records a skipped PDF.
Check the receipt for a `manuscript.pdf` output digest before using a PDF
from a previous run. When both tools are present, missing figures cause an
error with replay instructions. The renderer stages conversions before
replacing the previous artifacts and writes the receipt last.

## Verify an existing render

`--check` reads the receipt and recomputes the source and output inventories.
It checks the configuration, bibliography, ordered sections, renderer names,
requested and skipped formats, figures and artifacts. Each inline figure
reference is tied to its resolved path inside the checkout. A figure that
appears after a preview also makes its receipt stale. The check preserves the
recorded tool choices and runs without Pandoc or XeLaTeX.

A failed check exits with status 1. Correct any source errors and render again
with the intended formats and output directory. Invalid render requests and
converter failures exit with status 2. Keep the generated files and receipt
together. The hashes detect drift and do not authenticate the author.

## Run the renderer tests

The [CLI](../../scripts/render_manuscript.py) delegates to
[`p3if.manuscript`](../../src/p3if/manuscript.py). Its `validate_manuscript`,
`render_manuscript`, `check_manuscript` and `main` functions remain importable
through the script. The framework classes load on first use so the CLI can
run without the scientific dependencies.

In the isolated preview environment, install pytest alongside PyYAML.
Use the following command to exercise the renderer without loading the
framework fixtures or requiring pytest-xdist.

```bash
python -m pip install pytest PyYAML
python -m pytest -q -rs -o addopts="" --noconftest tests/unit/test_render_manuscript.py
```

The tests use real executables. Install Pandoc and XeLaTeX for the conversion
cases. The PDF test also inspects text and images when Poppler's
`pdftotext` and `pdfimages` are available. The framework export test needs
the full package dependencies. Check the skip summary for missing tools or
packages.

## Full scientific replay and pinned Template render

The [manuscript recipe](../manuscript/README.md) runs
`python -m docs.reproduce_interchange` and renders the numbered article through
the pinned docxology/template pipeline. It requires Git, uv, Pandoc with a
matching pandoc-crossref, and XeLaTeX. That workflow measures the shipped
ScienceResearch example and a controlled revision of the synthetic intake
graph. Its study receipts and packet directories are indexed in the
[documentation index](../documentation-index.md).
