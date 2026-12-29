"""Exercise the offline manuscript CLI against a synthetic checkout."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

CLI = Path(__file__).resolve().parents[2] / "scripts" / "render_manuscript.py"
MANUSCRIPT = Path("docs/manuscript")
DEFAULT_OUTPUT = Path("output/manuscript")
FIGURE = Path("output/figures/declared-coverage.png")
COMBINED = "_combined_manuscript.md"
HTML = "manuscript.html"
PDF = "manuscript.pdf"
MANIFEST = "render_manifest.json"
REFERENCE_TITLE = "A Field Guide to Synthetic Graphs"


@pytest.fixture
def manuscript(tmp_path: Path) -> Path:
    """Create two body sections, a citeproc bibliography, and an unreplayed figure link."""
    root = tmp_path / "checkout"
    source = root / MANUSCRIPT
    (source / "figures").mkdir(parents=True)
    files = {
        "README.md": "# Synthetic manuscript fixture\n",
        "config.yaml": (
            'paper:\n  title: Synthetic Graph Census\n  version: "1.0"\n'
            "authors:\n  - name: Casey Example\n"
            "publication:\n  github_repository: example/census\n"
            "files:\n  - 01_background.md\n  - 03_results.md\n  - 99_references.md\n"
        ),
        "references.bib": (
            "@article{rowan2024,\n"
            "  author = {Rowan, Avery},\n"
            f"  title = {{{REFERENCE_TITLE}}},\n"
            "  journal = {Synthetic Graph Review},\n"
            "  year = {2024}\n"
            "}\n"
        ),
        "01_background.md": "# Background\n\nPublished methods [@rowan2024] inform the census.\n",
        "03_results.md": (
            "# Results\n\nThe census counted two links.\n\n"
            f"![Synthetic coverage](../../{FIGURE.as_posix()}){{#fig:declared-coverage}}\n"
        ),
        "99_references.md": "# References\n\n::: {#refs}\n:::\n",
    }
    for name, content in files.items():
        (source / name).write_text(content, encoding="utf-8")
    return root


def _run(
    root: Path, *args: str | Path, without_tools: bool = False
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), "--root", str(root), *map(str, args)],
        cwd=root.parent,
        env={**os.environ, "PATH": ""} if without_tools else None,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _succeeded(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0, result.stdout + result.stderr


def _rejected(result: subprocess.CompletedProcess[str]) -> str:
    diagnostic = result.stdout + result.stderr
    assert result.returncode > 0, diagnostic
    assert "traceback" not in diagnostic.casefold(), diagnostic
    return diagnostic


def _write_figure(root: Path, rgb: bytes = b"\x1c\x72\xb1") -> bytes:
    """Write a valid two-pixel-wide RGB PNG without requiring a plotting dependency."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\0" + rgb * 2))
        + chunk(b"IEND", b"")
    )
    figure = root / FIGURE
    figure.parent.mkdir(parents=True, exist_ok=True)
    figure.write_bytes(png)
    return png


class _Images(HTMLParser):
    def __init__(self, markup: str) -> None:
        super().__init__()
        self.sources: list[str] = []
        self.feed(markup)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "img":
            src = dict(attrs).get("src")
            assert src, "HTML contains an image without a source"
            self.sources.append(src)


def _local_image(source: str, html_path: Path) -> bytes:
    if source.startswith("data:"):
        return base64.b64decode(source.split(",", 1)[1])
    uri = urlsplit(source)
    assert uri.scheme in ("", "file") and not uri.netloc, source
    return (html_path.parent / unquote(uri.path)).read_bytes()


def _require_tools(*tools: str) -> None:
    missing = [tool for tool in tools if shutil.which(tool) is None]
    if missing:
        pytest.skip(f"optional manuscript tools unavailable: {', '.join(missing)}")


@pytest.mark.parametrize("with_pandoc", [False, True], ids=["builtin", "pandoc"])
def test_preview_without_replay(manuscript: Path, with_pandoc: bool) -> None:
    if with_pandoc:
        _require_tools("pandoc")
    _succeeded(_run(manuscript, "--formats", "md,html", without_tools=not with_pandoc))
    output = manuscript / DEFAULT_OUTPUT
    markdown = (output / COMBINED).read_text(encoding="utf-8")
    assert markdown.index("# Background") < markdown.index("# Results")
    html_path = output / HTML
    html = html_path.read_text(encoding="utf-8")
    assert "The census counted two links." in html
    assert "preview" in html.casefold()
    for source in _Images(html).sources:
        assert _local_image(source, html_path), f"broken preview image: {source}"
    if with_pandoc:
        assert REFERENCE_TITLE in html
        assert "[@rowan2024]" not in html
    _succeeded(_run(manuscript, "--check", without_tools=not with_pandoc))


@pytest.mark.parametrize(
    ("relative_path", "old", "new"),
    [
        (MANUSCRIPT / "config.yaml", 'version: "1.0"', 'version: "1.1"'),
        (MANUSCRIPT / "references.bib", "{2024}", "{2025}"),
        (MANUSCRIPT / "03_results.md", "two links", "three links"),
        (DEFAULT_OUTPUT / HTML, "two links", "three links"),
    ],
    ids=["config", "bibliography", "listed-section", "html-output"],
)
def test_check_rejects_stale_valid_files(
    manuscript: Path, relative_path: Path, old: str, new: str
) -> None:
    _succeeded(_run(manuscript, "--formats", "md,html", without_tools=True))
    _succeeded(_run(manuscript, "--check", without_tools=True))
    path = manuscript / relative_path
    original = path.read_text(encoding="utf-8")
    assert old in original, relative_path
    path.write_text(original.replace(old, new, 1), encoding="utf-8")
    _succeeded(_run(manuscript, "--validate-only", without_tools=True))
    _rejected(_run(manuscript, "--check", without_tools=True))


@pytest.mark.parametrize(
    ("table", "entry"),
    [
        ("sources", "03_results.md"),
        ("outputs", HTML),
        ("images", FIGURE.as_posix()),
        ("renderers", "html"),
    ],
    ids=["section", "output", "image", "renderer"],
)
def test_check_rejects_removed_manifest_entry(manuscript: Path, table: str, entry: str) -> None:
    _succeeded(_run(manuscript, "--formats", "md,html", without_tools=True))
    _succeeded(_run(manuscript, "--check", without_tools=True))
    path = manuscript / DEFAULT_OUTPUT / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest[table][entry]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    _rejected(_run(manuscript, "--check", without_tools=True))


@pytest.mark.parametrize(
    "replacement",
    ["{", "[]", "{}", None],
    ids=["invalid-json", "not-an-object", "empty-object", "invalid-source-table"],
)
def test_check_rejects_malformed_manifest(manuscript: Path, replacement: str | None) -> None:
    _succeeded(_run(manuscript, "--formats", "md", without_tools=True))
    path = manuscript / DEFAULT_OUTPUT / MANIFEST
    if replacement is None:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["sources"] = ["03_results.md"]
        replacement = json.dumps(manifest)
    path.write_text(replacement, encoding="utf-8")
    _rejected(_run(manuscript, "--check", without_tools=True))


def test_pandoc_html_resolves_figure_and_bibliography_from_custom_output(manuscript: Path) -> None:
    _require_tools("pandoc")
    png = _write_figure(manuscript)
    output = manuscript.parent / "published artifacts" / "article"
    _succeeded(_run(manuscript, "--formats", "md,html", "--output-dir", output))
    html_path = output / HTML
    html = html_path.read_text(encoding="utf-8")
    assert REFERENCE_TITLE in html
    assert "[@rowan2024]" not in html
    assert png in [_local_image(source, html_path) for source in _Images(html).sources]
    assert all(source.startswith("data:image/png;base64,") for source in _Images(html).sources)
    _succeeded(_run(manuscript, "--check", "--output-dir", output))

    _write_figure(manuscript, rgb=b"\xff\x20\x10")
    _rejected(_run(manuscript, "--check", "--output-dir", output))


def test_pandoc_rejects_unknown_citation_without_issuing_receipt(manuscript: Path) -> None:
    _require_tools("pandoc")
    _write_figure(manuscript)
    section = manuscript / MANUSCRIPT / "01_background.md"
    content = section.read_text(encoding="utf-8")
    section.write_text(content.replace("[@rowan2024]", "[@rowna2024]"), encoding="utf-8")

    _rejected(_run(manuscript, "--formats", "md,html"))
    assert not (manuscript / DEFAULT_OUTPUT / MANIFEST).exists()


def test_pdf_skips_when_render_tools_are_unavailable(manuscript: Path) -> None:
    _succeeded(_run(manuscript, "--formats", "md,html,pdf", without_tools=True))
    output = manuscript / DEFAULT_OUTPUT
    assert (output / COMBINED).is_file()
    assert (output / HTML).is_file()
    assert not (output / PDF).exists()
    _succeeded(_run(manuscript, "--check", without_tools=True))


def test_check_preserves_skipped_pdf_receipt_when_tools_become_available(manuscript: Path) -> None:
    _require_tools("pandoc", "xelatex")
    _succeeded(_run(manuscript, "--formats", "md,html,pdf", without_tools=True))
    output = manuscript / DEFAULT_OUTPUT
    receipt = output / MANIFEST
    original = receipt.read_bytes()
    assert not (output / PDF).exists()

    _succeeded(_run(manuscript, "--check"))
    assert receipt.read_bytes() == original
    assert not (output / PDF).exists()


def test_pdf_needs_replay_figure_and_renders_it_from_custom_output(manuscript: Path) -> None:
    _require_tools("pandoc", "xelatex")
    output = manuscript.parent / "published artifacts" / "pdf"
    diagnostic = _rejected(_run(manuscript, "--formats", "pdf", "--output-dir", output))
    assert re.search(r"\breplay\b|\breproduc", diagnostic, re.IGNORECASE), diagnostic
    path = output / PDF
    assert not path.exists()

    _write_figure(manuscript)
    _succeeded(_run(manuscript, "--formats", "pdf", "--output-dir", output))
    with path.open("rb") as stream:
        assert stream.read(5) == b"%PDF-"
    _succeeded(_run(manuscript, "--check", "--output-dir", output))

    if pdftotext := shutil.which("pdftotext"):
        text = subprocess.run(
            [pdftotext, str(path), "-"], capture_output=True, text=True, check=True, timeout=10
        ).stdout
        assert REFERENCE_TITLE.casefold() in " ".join(text.split()).casefold()
    if pdfimages := shutil.which("pdfimages"):
        images = subprocess.run(
            [pdfimages, "-list", str(path)], capture_output=True, text=True, check=True, timeout=10
        ).stdout
        assert re.search(r"^\s*\d+\s+\d+\s+image\s+2\s+1\b", images, re.MULTILINE), images


def test_imports_defer_framework_dependencies() -> None:
    """Import the actual command utility without any installed site packages."""
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "-c",
            "import p3if, sys\n"
            "from p3if.utils.command_runner import run_argv\n"
            "assert 'p3if.core' not in sys.modules and 'p3if.data' not in sys.modules\n"
            "assert set(p3if.__all__) <= set(dir(p3if))\n"
            "assert not hasattr(p3if, 'unknown_renderer_attribute')\n",
        ],
        env={**os.environ, "PYTHONPATH": str(CLI.parents[1] / "src")},
        cwd=CLI.parents[1],
        capture_output=True,
        text=True,
        timeout=10,
    )
    _succeeded(result)


def test_framework_exports_keep_identity() -> None:
    """Check every root export against its original class in the full environment."""
    pytest.importorskip("pydantic")
    import p3if
    from p3if import core, data, utils

    assert p3if.utils is utils
    assert set(p3if.__all__) <= set(dir(p3if))
    for name in p3if.__all__:
        source = data if name in {"DomainManager", "SyntheticDataGenerator", "DomainData"} else core
        assert getattr(p3if, name) is getattr(source, name)
    with pytest.raises(AttributeError):
        getattr(p3if, "unknown_renderer_attribute")


def test_runner_uses_literal_arguments_and_reports_failures(tmp_path: Path) -> None:
    """Exercise literal argv, stdin, failure and timeout paths with real processes."""
    from p3if.utils.command_runner import run_argv

    literal = "$(touch unexpected) ; 'quoted path' $HOME"
    output = run_argv(
        [sys.executable, "-c", "import sys; print(sys.argv[1], input())", literal],
        cwd=tmp_path,
        input_text="résumé\n",
    )
    assert output == f"{literal} résumé\n"
    assert not (tmp_path / "unexpected").exists()
    with pytest.raises(ValueError, match="executable"):
        run_argv([])
    with pytest.raises(RuntimeError, match="rejected"):
        run_argv([sys.executable, "-c", "raise SystemExit('rejected')"])
    with pytest.raises(RuntimeError, match="timed out"):
        run_argv([sys.executable, "-c", "import time; time.sleep(1)"], timeout=0)


def test_cli_and_api_defaults_are_preview_only(manuscript: Path) -> None:
    """A missing replay image must never trigger an implicit PDF attempt."""
    from p3if import manuscript as renderer
    from scripts import render_manuscript as entry

    assert entry.render_manuscript is renderer.render_manuscript
    assert entry.validate_manuscript is renderer.validate_manuscript
    assert entry.check_manuscript is renderer.check_manuscript
    assert entry.main is renderer.main
    assert renderer.main(["--root", str(manuscript), "--validate-only"]) == 0
    assert not (manuscript / DEFAULT_OUTPUT).exists()
    assert renderer.main(["--root", str(manuscript), "--check"]) == 1

    record = renderer.render_manuscript(manuscript)
    assert record["formats"] == ["md", "html"]
    assert record["skipped"] == []
    assert set(record["outputs"]) == {COMBINED, HTML}
    assert record["images"] == {FIGURE.as_posix(): None}
    output = manuscript / DEFAULT_OUTPUT
    first = (output / MANIFEST).read_bytes()
    _succeeded(_run(manuscript))
    assert (output / MANIFEST).read_bytes() == first
    assert not (output / PDF).exists()
    _succeeded(_run(manuscript, "--check", without_tools=True))
    assert (output / MANIFEST).read_bytes() == first
    _write_figure(manuscript)
    assert "manuscript.render.images" in _rejected(_run(manuscript, "--check"))


def test_cli_formats_and_exit_codes(manuscript: Path) -> None:
    """Keep argument normalization, validation precedence and failure codes."""
    from p3if.manuscript import main

    args = ["--root", str(manuscript)]
    assert main([*args, "--validate-only", "--check"]) == 0
    for formats in ("", "md,md", "epub"):
        assert main([*args, "--formats", formats]) == 2
    assert main([*args, "--formats", " md , "]) == 0
    output = manuscript / DEFAULT_OUTPUT
    assert {path.name for path in output.iterdir()} == {COMBINED, MANIFEST}
    assert main([*args, "--check"]) == 0


@pytest.mark.parametrize(
    "bad_files",
    ["[]", "['01_background.md', './01_background.md']", "[null]", "['../outside.md']"],
)
def test_invalid_section_list_is_rejected(manuscript: Path, bad_files: str) -> None:
    """A required source inventory cannot be empty, ambiguous or outside the manuscript."""
    from p3if.manuscript import validate_manuscript

    path = manuscript / MANUSCRIPT / "config.yaml"
    prefix = path.read_text(encoding="utf-8").split("files:")[0]
    path.write_text(f"{prefix}files: {bad_files}\n", encoding="utf-8")
    failures = {c["check"] for c in validate_manuscript(manuscript) if c["status"] == "fail"}
    assert "manuscript.files" in failures


@pytest.mark.parametrize(
    "image",
    [
        "![a](https://example.invalid/image.png)",
        "![b](//example.invalid/image.png)",
        "![c](%2E%2E/%2E%2E/%2E%2E/secret.png)",
        "![d](file:///tmp/figure.png)",
        "![e](local.png){src=other.png}",
        "![f][reference]",
    ],
)
def test_reject_unsupported_or_escaping_images(manuscript: Path, image: str) -> None:
    """Reject unsafe or ambiguous sources before running a converter."""
    from p3if.manuscript import render_manuscript

    (manuscript / MANUSCRIPT / "03_results.md").write_text(image, encoding="utf-8")
    with pytest.raises(ValueError, match="image"):
        render_manuscript(manuscript, formats=("md",))
    assert not (manuscript / DEFAULT_OUTPUT / MANIFEST).exists()


def test_escaping_symlinks_cannot_supply_images_or_receive_outputs(manuscript: Path) -> None:
    """Read and write only the approved files, including with custom paths."""
    from p3if.manuscript import render_manuscript

    outside = manuscript.parent / "outside.png"
    outside.write_bytes(b"unchanged")
    image = manuscript / FIGURE
    image.parent.mkdir(parents=True)
    image.symlink_to(outside)
    with pytest.raises(ValueError, match="escapes"):
        render_manuscript(manuscript, formats=("md",))
    image.unlink()
    output = manuscript / DEFAULT_OUTPUT
    output.mkdir(parents=True)
    (output / MANIFEST).symlink_to(outside)
    with pytest.raises(ValueError, match="symbolic link"):
        render_manuscript(manuscript, formats=("md",))
    assert not (output / COMBINED).exists()
    assert outside.read_bytes() == b"unchanged"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("formats", "md,html"),
        ("formats", ["md", "html", "html"]),
        ("renderers", False),
        ("renderers", {"md": "builtin-concat", "html": "pandoc"}),
        ("renderers", {"md": "unknown", "html": "builtin-html"}),
        ("skipped", ["pdf"]),
        ("images", {"../extra.png": None}),
        ("outputs", {"../other.html": "0" * 64}),
        ("schema", "docxology-manuscript-render/2"),
    ],
)
def test_inconsistent_manifest_is_rejected(manuscript: Path, key: str, value: object) -> None:
    """Check inventory, renderer identity and skipped formats without external tools."""
    from p3if.manuscript import check_manuscript

    _succeeded(_run(manuscript, without_tools=True))
    path = manuscript / DEFAULT_OUTPUT / MANIFEST
    manifest = json.loads(path.read_bytes())
    manifest[key] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert any(check["status"] == "fail" for check in check_manuscript(manuscript))


def test_duplicate_manifest_keys_and_rehashed_combination_are_rejected(manuscript: Path) -> None:
    """An updated output hash cannot change the configured section order or content."""
    from p3if.manuscript import check_manuscript, render_manuscript

    output = manuscript / DEFAULT_OUTPUT
    manifest = render_manuscript(manuscript, formats=("md",))
    path = output / MANIFEST
    duplicate = json.dumps(manifest).replace(
        '"md": "builtin-concat"', '"md": "bad", "md": "builtin-concat"'
    )
    path.write_text(duplicate, encoding="utf-8")
    assert "duplicate keys" in check_manuscript(manuscript)[-1]["detail"]
    combined = output / COMBINED
    changed = combined.read_bytes().replace(b"two links", b"six links")
    combined.write_bytes(changed)
    manifest["outputs"][COMBINED] = hashlib.sha256(changed).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert check_manuscript(manuscript)[-1]["status"] == "fail"


def test_builtin_html_escapes_text_and_resolves_custom_output(manuscript: Path) -> None:
    """The local preview keeps its image link valid from an arbitrary destination."""
    png = _write_figure(manuscript)
    source = manuscript / MANUSCRIPT / "01_background.md"
    source.write_text(
        "- One\n- Two\n\n# Header\n\n* Three\n\n<script>test</script>\n", encoding="utf-8"
    )
    output = manuscript.parent / "space & punctuation" / "preview"
    _succeeded(_run(manuscript, "--output-dir", output, without_tools=True))
    page = output / HTML
    markup = page.read_text(encoding="utf-8")
    assert "<li>One</li>" in markup and "&lt;script&gt;" in markup
    assert [_local_image(url, page) for url in _Images(markup).sources] == [png]
    _succeeded(_run(manuscript, "--output-dir", output, "--check"))


@pytest.mark.parametrize("prefix", ["# ", "- "], ids=["heading", "list"])
def test_builtin_images_outside_paragraphs(manuscript: Path, prefix: str) -> None:
    """Available inline images should remain visible in supported block types."""
    png = _write_figure(manuscript)
    section = manuscript / MANUSCRIPT / "03_results.md"
    section.write_text(
        f'{prefix}<test> ![A "caption"](../../{FIGURE.as_posix()})\n', encoding="utf-8"
    )
    _succeeded(_run(manuscript, without_tools=True))
    path = manuscript / DEFAULT_OUTPUT / HTML
    page = path.read_text(encoding="utf-8")
    assert [_local_image(url, path) for url in _Images(page).sources] == [png]
    assert "&lt;test&gt;" in page and 'alt="A &quot;caption&quot;"' in page
    _succeeded(_run(manuscript, "--check", without_tools=True))


def test_failed_pandoc_rerender_preserves_last_success(manuscript: Path) -> None:
    """A failing citation pass leaves the prior artifacts and receipt together."""
    _require_tools("pandoc")
    from p3if.manuscript import render_manuscript

    output = manuscript.parent / "render $(touch unexpected)"
    render_manuscript(manuscript, output)
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    source = manuscript / MANUSCRIPT / "01_background.md"
    source.write_text("See [@unknown].\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="pandoc"):
        render_manuscript(manuscript, output)
    assert {p.name: p.read_bytes() for p in output.iterdir()} == before
    assert not (manuscript / MANUSCRIPT / "unexpected").exists()


@pytest.mark.parametrize(
    ("filename", "content", "failed"),
    [
        ("config.yaml", None, "manuscript.config"),
        ("config.yaml", b"[]", "manuscript.config.parse"),
        ("config.yaml", b"files: [", "manuscript.config.parse"),
        ("config.yaml", b"paper: null", "manuscript.title"),
        ("03_results.md", None, "manuscript.files.exist"),
        ("03_results.md", b"   \n", "manuscript.files.exist"),
        ("03_results.md", b"\xff", "manuscript.sources"),
        ("03_results.md", b"{{draft}}", "manuscript.placeholders"),
        ("03_results.md", b"![hidden](//example.invalid/a)", "manuscript.images"),
    ],
)
def test_invalid_source_checks_are_read_only(
    manuscript: Path, filename: str, content: bytes | None, failed: str
) -> None:
    """Report invalid inputs without invoking converters or issuing a receipt."""
    from p3if.manuscript import check_manuscript, validate_manuscript

    path = manuscript / MANUSCRIPT / filename
    if content is None:
        path.unlink()
    else:
        path.write_bytes(content)
    result = validate_manuscript(manuscript)
    assert failed in {c["check"] for c in result if c["status"] == "fail"}
    assert check_manuscript(manuscript) == result
    assert not (manuscript / DEFAULT_OUTPUT).exists()


def test_source_output_collision_is_rejected(manuscript: Path) -> None:
    """A custom destination must never overwrite an ordered section."""
    from p3if.manuscript import render_manuscript

    source = manuscript / MANUSCRIPT
    section = source / COMBINED
    section.write_text("# Keep this source", encoding="utf-8")
    with (source / "config.yaml").open("a", encoding="utf-8") as config:
        config.write(f"  - {COMBINED}\n")
    with pytest.raises(ValueError, match="overwrite"):
        render_manuscript(manuscript, output_dir=source, formats=("md",))
    assert section.read_text(encoding="utf-8") == "# Keep this source"
    assert not (source / MANIFEST).exists()


@pytest.mark.parametrize("leaf", [True, False], ids=["output-directory", "parent"])
def test_redirected_default_output_requires_explicit_path(manuscript: Path, leaf: bool) -> None:
    """Default rendering and checking must not silently follow a directory link."""
    from p3if.manuscript import check_manuscript, render_manuscript

    # Keep every figure path out of the redirected parent in this output-only test.
    (manuscript / MANUSCRIPT / "03_results.md").write_text("# Results\n", encoding="utf-8")
    output = manuscript / DEFAULT_OUTPUT
    outside = manuscript.parent / "sibling"
    outside.mkdir()
    if leaf:
        output.parent.mkdir(parents=True)
        output.symlink_to(outside, target_is_directory=True)
        destination = outside
    else:
        output.parent.symlink_to(outside, target_is_directory=True)
        destination = outside / output.name
        destination.mkdir()
    victim = destination / COMBINED
    victim.write_bytes(b"keep me")
    with pytest.raises(ValueError, match="output"):
        render_manuscript(manuscript, formats=("md",))
    assert victim.read_bytes() == b"keep me"
    assert not (destination / MANIFEST).exists()
    render_manuscript(manuscript, destination, ("md",))
    assert not any(c["status"] == "fail" for c in check_manuscript(manuscript, destination))
    assert any(c["status"] == "fail" for c in check_manuscript(manuscript))


def test_existing_source_alias_is_protected(manuscript: Path) -> None:
    """Different path spellings can identify the same underlying source."""
    from p3if.manuscript import render_manuscript

    source = manuscript / MANUSCRIPT
    section = source / COMBINED.upper()
    section.write_bytes(b"  # Keep this source  \n")
    target = source / COMBINED
    if not target.exists():
        target.hardlink_to(section)
    with (source / "config.yaml").open("a", encoding="utf-8") as config:
        config.write(f"  - {section.name}\n")
    with pytest.raises(ValueError, match="overwrite"):
        render_manuscript(manuscript, source, ("md",))
    assert target.samefile(section)
    assert section.read_bytes() == b"  # Keep this source  \n"
    assert not (source / MANIFEST).exists()


def test_swapped_figure_symlinks_invalidate_receipt(manuscript: Path) -> None:
    """A changed reference can leave the set of image digests unchanged."""
    from p3if.manuscript import check_manuscript, render_manuscript

    source = manuscript / MANUSCRIPT
    red, blue = source / "red.png", source / "blue.png"
    red.write_bytes(_write_figure(manuscript, b"\xff\0\0"))
    blue.write_bytes(_write_figure(manuscript, b"\0\0\xff"))
    first, second = source / "first.png", source / "second.png"
    first.symlink_to(red)
    second.symlink_to(blue)
    (source / "03_results.md").write_text(
        "![First](first.png)\n\n![Second](second.png)\n", encoding="utf-8"
    )
    original = render_manuscript(manuscript, formats=("md",))
    assert not any(c["status"] == "fail" for c in check_manuscript(manuscript))
    first.unlink()
    second.unlink()
    first.symlink_to(blue)
    second.symlink_to(red)
    failures = {c["check"] for c in check_manuscript(manuscript) if c["status"] == "fail"}
    assert "manuscript.render.image_targets" in failures
    assert render_manuscript(manuscript, formats=("md",))["images"] == original["images"]


def test_receipt_cannot_mix_builtin_html_with_rendered_pdf(manuscript: Path) -> None:
    """The same Pandoc discovery governs both conversions in one render."""
    _require_tools("pandoc", "xelatex")
    from p3if.manuscript import check_manuscript, render_manuscript

    _write_figure(manuscript)
    _succeeded(_run(manuscript, without_tools=True))
    receipt = manuscript / DEFAULT_OUTPUT / MANIFEST
    merged = json.loads(receipt.read_bytes())
    pdf = render_manuscript(manuscript, formats=("pdf",))
    merged["formats"].append("pdf")
    merged["renderers"]["pdf"] = pdf["renderers"]["pdf"]
    merged["outputs"][PDF] = pdf["outputs"][PDF]
    receipt.write_text(json.dumps(merged), encoding="utf-8")
    assert any(c["status"] == "fail" for c in check_manuscript(manuscript))
