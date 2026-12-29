"""Validate, render and verify the ordered P3IF manuscript offline.

Use render_manuscript(Path(".")) for a Markdown and HTML preview, then
check_manuscript(Path(".")) to verify the source and artifact digests.
PyYAML reads the configuration. Pandoc adds citation processing and XeLaTeX
provides optional PDF output. No scientific replay or download is performed.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, TypedDict
from urllib.parse import quote, unquote

import yaml

from p3if.utils.command_runner import run_argv

MANUSCRIPT_DIR = Path("docs/manuscript")
DEFAULT_OUTPUT_DIR = Path("output/manuscript")
RENDER_SCHEMA = "docxology-manuscript-render/3"
SOURCE_DATE_EPOCH = "1798156800"
_OUTPUTS = {"md": "_combined_manuscript.md", "html": "manuscript.html", "pdf": "manuscript.pdf"}
_MANIFEST = "render_manifest.json"
_PANDOC_MARKDOWN = "markdown-yaml_metadata_block-raw_html-raw_tex-raw_attribute"
_REPLAY = "run python -m docs.reproduce_interchange from the repository root"
_PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}|<<[A-Z][A-Z0-9_]+>>")
_IMAGE = re.compile(r"!\[([^\[\]\r\n]*)\]\((<[^<>\r\n]+>|[^()<>\s]+)\)([ \t]*\{[^}\r\n]*\})?")
_IMAGE_ID = re.compile(r"\{#[\w:.-]+\}")
_STYLE = (
    "body{max-width:52rem;margin:2rem auto;padding:0 1.25rem;font:16px/1.55 system-ui,sans-serif;}"
    "pre,code{font-family:ui-monospace,monospace;}img{max-width:100%;}"
    "table{border-collapse:collapse;}td,th{padding:.25rem .5rem;border:1px solid #999;}"
)


class _Inputs(TypedDict):
    """Inventory keyed by source-relative names and repository-relative images."""

    title: str
    version: str
    sources: dict[str, str]
    bibliography: str
    config: str
    images: dict[str, str | None]
    image_targets: dict[str, dict[str, str]]


class _Manifest(_Inputs):
    """Deterministic verification record for a single set of requested formats."""

    schema: str
    outputs: dict[str, str]
    formats: list[str]
    renderers: dict[str, str]
    skipped: list[str]


def _sha256(path: Path) -> str:
    """Digest raw bytes, including original line endings."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _check(check_id: str, level: str, ok: bool, detail: str) -> dict[str, str]:
    """Represent a required or recommended check for both CLI and API callers."""
    return {
        "check": check_id,
        "level": level,
        "status": "pass" if ok else ("fail" if level == "required" else "warn"),
        "detail": detail,
    }


def _load_config(root: Path) -> dict[str, Any]:
    """Read the YAML mapping without constructing Python objects."""
    p = root / MANUSCRIPT_DIR / "config.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("docs/manuscript/config.yaml must contain a mapping")
    return data


def _listed(root: Path, config: Mapping[str, object]) -> tuple[list[str], list[str]]:
    """Keep the configured order while rejecting aliases and escaping sections."""
    value = config.get("files")
    names, errors = [], []
    if not isinstance(value, list) or not value:
        return [], ["config.yaml: files must be a non-empty list"]
    base = (root / MANUSCRIPT_DIR).resolve()
    seen = set()
    for item in value:
        if not isinstance(item, str) or not item.strip() or "\x00" in item:
            errors.append(f"config.yaml: invalid file entry {item!r}")
            continue
        cand = (base / item).resolve()
        if Path(item).is_absolute() or not cand.is_relative_to(base):
            errors.append(f"config.yaml: file escapes docs/manuscript/: {item}")
            continue
        if cand in seen:
            errors.append(f"config.yaml: duplicate section: {item}")
            continue
        seen.add(cand)
        names.append(item)
    return names, errors


def validate_manuscript(root: Path) -> list[dict[str, str]]:
    """Validate local metadata and the ordered manuscript without writing files.

    Args:
        root: Checkout containing docs/manuscript.

    Returns:
        Named checks with pass, warn or fail status and a diagnostic.
    """
    try:
        return _validate_sources(Path(root).resolve())
    except (OSError, ValueError, RuntimeError) as exc:
        return [_check("manuscript.sources", "required", False, str(exc))]


def _validate_sources(root: Path) -> list[dict[str, str]]:
    """Inspect the resolved source tree without invoking a converter."""
    base = (root / MANUSCRIPT_DIR).resolve()
    checks = []
    local_dir = base.is_relative_to(root) and base.is_dir()
    checks.append(_check("manuscript.dir", "required", local_dir, str(MANUSCRIPT_DIR)))
    if not local_dir:
        return checks
    cp = base / "config.yaml"
    local_config = cp.resolve().is_relative_to(base) and cp.is_file()
    checks.append(
        _check("manuscript.config", "required", local_config, str(MANUSCRIPT_DIR / "config.yaml"))
    )
    checks.append(
        _check(
            "manuscript.readme",
            "required",
            (base / "README.md").is_file(),
            str(MANUSCRIPT_DIR / "README.md"),
        )
    )
    bib = base / "references.bib"
    local_bib = bib.resolve().is_relative_to(base) and bib.is_file() and bib.stat().st_size > 0
    checks.append(
        _check(
            "manuscript.references", "required", local_bib, str(MANUSCRIPT_DIR / "references.bib")
        )
    )
    if not local_config:
        return checks
    try:
        config = _load_config(root)
    except (OSError, ValueError, yaml.YAMLError) as e:
        checks.append(
            _check("manuscript.config.parse", "required", False, f"cannot parse config.yaml: {e}")
        )
        return checks
    paper = config.get("paper")
    if not isinstance(paper, dict):
        paper = {}
    title = paper.get("title")
    version = paper.get("version")
    checks.append(
        _check(
            "manuscript.title",
            "required",
            isinstance(title, str) and bool(title.strip()) and "![" not in title,
            repr(title),
        )
    )
    checks.append(
        _check(
            "manuscript.version",
            "required",
            isinstance(version, str) and bool(version.strip()),
            repr(version),
        )
    )
    authors = config.get("authors")
    ok = (
        isinstance(authors, list)
        and bool(authors)
        and all(
            isinstance(a, dict) and (a.get("name") or a.get("family-names") or a.get("family"))
            for a in authors
        )
    )
    checks.append(
        _check(
            "manuscript.authors",
            "required",
            ok,
            f"{len(authors) if isinstance(authors, list) else 0} author(s)",
        )
    )
    pub = config.get("publication")
    checks.append(
        _check(
            "manuscript.publication",
            "recommended",
            isinstance(pub, dict) and bool(pub),
            "config.yaml publication block",
        )
    )
    names, errors = _listed(root, config)
    checks.append(
        _check(
            "manuscript.files",
            "required",
            not errors and bool(names),
            "; ".join(errors) or f"{len(names)} sections",
        )
    )
    missing, placeholders = [], []
    sections: dict[str, str] = {}
    for n in names:
        c = base / n
        text = c.read_text(encoding="utf-8") if c.is_file() else ""
        if not text.strip():
            missing.append(n)
            continue
        sections[n] = text
        if _PLACEHOLDER.search(text):
            placeholders.append(n)
    checks.append(
        _check(
            "manuscript.files.exist",
            "required",
            not missing,
            ", ".join(missing) or "all present and non-empty",
        )
    )
    checks.append(
        _check(
            "manuscript.placeholders",
            "required",
            not placeholders,
            ", ".join(placeholders) or "no unresolved placeholders",
        )
    )
    try:
        _image_paths(root, base, sections)
    except ValueError as exc:
        checks.append(_check("manuscript.images", "required", False, str(exc)))
    checks.append(
        _check(
            "manuscript.figures",
            "recommended",
            (base / "figures").is_dir(),
            str(MANUSCRIPT_DIR / "figures"),
        )
    )
    return checks


def _join_sections(sections: Iterable[str]) -> str:
    """Separate ordered sections by one blank line and end with a newline."""
    return "\n\n".join(text.strip() for text in sections) + "\n"


def _image_paths(
    root: Path, base: Path, sections: Mapping[str, str]
) -> dict[tuple[str, str], Path]:
    """Resolve simple inline image targets within the checkout, not the output directory."""
    paths = {}
    for name, text in sections.items():
        after = 0
        for match in _IMAGE.finditer(text):
            attrs = match[3]
            if (
                text.find("![", after, match.start()) != -1
                or attrs
                and not _IMAGE_ID.fullmatch(attrs.strip())
            ):
                raise ValueError(f"{name}: expected an inline local image with at most an image ID")
            after = match.end()
            target = unquote(match[2].removeprefix("<").removesuffix(">"))
            if Path(target).is_absolute() or any(c in target for c in ":?#\\\x00"):
                raise ValueError(f"{name}: image must be a relative local path: {match[2]}")
            path = (base / name).parent.joinpath(target).resolve()
            if not path.is_relative_to(root):
                raise ValueError(f"{name}: image escapes the repository: {match[2]}")
            paths[name, match[2]] = path
        if text.find("![", after) != -1:
            raise ValueError(f"{name}: expected an inline local image: ![caption](path)")
    return paths


def _read_inputs(
    root: Path, base: Path
) -> tuple[dict[str, str], dict[tuple[str, str], Path], _Inputs]:
    """Inventory the authoritative sources and resolved assets independently of any receipt."""
    config = _load_config(root)
    names, errors = _listed(root, config)
    if errors:
        raise ValueError("; ".join(errors))
    sections = {n: (base / n).read_text(encoding="utf-8") for n in names}
    paths = _image_paths(root, base, sections)
    # A null entry records an unavailable dependency in a preview, never a consumed image.
    images = {
        p.relative_to(root).as_posix(): _sha256(p) if p.is_file() and p.stat().st_size else None
        for p in set(paths.values())
    }
    # A set of file digests alone cannot detect two symlinks exchanging targets.
    image_targets: dict[str, dict[str, str]] = {}
    for (section, target), path in paths.items():
        image_targets.setdefault(section, {})[target] = path.relative_to(root).as_posix()
    inputs: _Inputs = {
        "title": config["paper"]["title"],
        "version": config["paper"]["version"],
        "sources": {n: _sha256(base / n) for n in names},
        "bibliography": _sha256(base / "references.bib"),
        "config": _sha256(base / "config.yaml"),
        "images": images,
        "image_targets": image_targets,
    }
    return sections, paths, inputs


def _render_markdown(
    root: Path,
    relative_to: Path | None,
    sections: Mapping[str, str],
    paths: Mapping[tuple[str, str], Path],
    images: Mapping[str, str | None],
) -> str:
    """Rewrite only validated image targets, leaving the combined source intact."""

    def section(name: str, text: str) -> str:
        def replace(match: re.Match[str]) -> str:
            path = paths[name, match[2]]
            if images[path.relative_to(root).as_posix()] is None:
                return "*Figure unavailable in this preview.*"
            if relative_to is None:
                # Give sandboxed Pandoc the checked bytes, never a resource to fetch.
                media_type = mimetypes.guess_type(path.name)[0]
                if not media_type or not media_type.startswith("image/"):
                    raise ValueError(f"unknown image type: {path.name}")
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != images[path.relative_to(root).as_posix()]:
                    raise ValueError(f"figure changed during render: {path.name}")
                uri = f"data:{media_type};base64,{base64.b64encode(data).decode('ascii')}"
            else:
                uri = quote(Path(os.path.relpath(path, relative_to)).as_posix())
            return f"![{match[1]}]({uri}){match[3] or ''}"

        return _IMAGE.sub(replace, text)

    return _join_sections(section(name, text) for name, text in sections.items())


def _fallback_html(md: str, title: str, missing_images: bool) -> str:
    """Escape untrusted text and show an explicit preview without citation processing."""

    def inline(paragraph: str) -> str:
        parts, after = [], 0
        for match in _IMAGE.finditer(paragraph):
            parts.append(html.escape(paragraph[after : match.start()]))
            parts.append(f'<img src="{html.escape(match[2])}" alt="{html.escape(match[1])}">')
            after = match.end()
        parts.append(html.escape(paragraph[after:]))
        return "".join(parts)

    notice = "Citations are not processed without Pandoc."
    if missing_images:
        notice += f" To generate the missing figures, {_REPLAY}."
    body = [f"<p><strong>Preview:</strong> {notice}</p>"]
    in_list = False
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = [line for line in map(str.strip, block.splitlines()) if line]
        if not lines:
            continue
        h = re.match(r"^(#{1,6})\s+(.*)$", lines[0])
        if h and len(lines) == 1:
            if in_list:
                body.append("</ul>")
                in_list = False
            lvl = len(h.group(1))
            body.append(f"<h{lvl}>{inline(h.group(2))}</h{lvl}>")
            continue
        if all(line.startswith(("- ", "* ")) for line in lines):
            if not in_list:
                body.append("<ul>")
                in_list = True
            for line in lines:
                body.append(f"<li>{inline(line[2:])}</li>")
            continue
        if in_list:
            body.append("</ul>")
            in_list = False
        body.append("<p>" + inline(" ".join(lines)) + "</p>")
    if in_list:
        body.append("</ul>")
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(title)}</title>\n<style>{_STYLE}</style>\n"
        "</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n"
    )


def _requested_formats(formats: Iterable[str]) -> tuple[str, ...]:
    """Require distinct supported format names in request order."""
    requested = tuple(formats)
    if (
        not requested
        or any(not isinstance(f, str) or f not in _OUTPUTS for f in requested)
        or len(set(requested)) != len(requested)
    ):
        raise ValueError("formats must be a non-empty list of distinct md, html, or pdf values")
    return requested


def _output_directory(root: Path, output_dir: Path | None) -> Path:
    """Require an explicit destination to redirect the default checkout output."""
    if output_dir is not None:
        return Path(output_dir).resolve()
    out = root / DEFAULT_OUTPUT_DIR
    if out.resolve() != out:
        raise ValueError("default output directory is redirected; specify --output-dir explicitly")
    return out


def _output_file(out: Path, name: str) -> Path:
    """Use fixed output names and never follow a symlink to another file."""
    path = out / name
    if path.is_symlink():
        raise ValueError(f"output must not be a symbolic link: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"output must be a regular file: {path}")
    return path


def _output_digests(out: Path, renderers: Mapping[str, str]) -> dict[str, str]:
    """Hash every expected artifact without using paths supplied by the receipt."""
    digests = {}
    for fmt in renderers:
        name = _OUTPUTS[fmt]
        path = _output_file(out, name)
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"missing or empty render output: {path}")
        digests[name] = _sha256(path)
    return digests


def _run_pandoc(pandoc: str, base: Path, markdown: str, title: str, *args: str) -> None:
    """Resolve citations from the local bibliography and fail on any Pandoc warning."""
    cmd = [
        pandoc,
        "-",
        "-f",
        _PANDOC_MARKDOWN,
        "--sandbox",
        "--citeproc",
        "--bibliography",
        "references.bib",
        "--fail-if-warnings",
        "--metadata",
        f"title={title}",
        *args,
    ]
    run_argv(
        cmd,
        cwd=base,
        input_text=markdown,
        env=dict(os.environ, SOURCE_DATE_EPOCH=SOURCE_DATE_EPOCH),
    )


def render_manuscript(
    root: Path,
    output_dir: Path | None = None,
    formats: Iterable[str] = ("md", "html"),
) -> _Manifest:
    """Render an offline preview or an explicitly requested PDF.

    Args:
        root: Checkout containing the manuscript sources and any replayed figures.
        output_dir: Artifact directory, defaulting to output/manuscript under root.
        formats: Distinct md, html and pdf names. Combined Markdown is always written.

    Returns:
        The recorded input and output digests, renderers and any skipped PDF.

    Raises:
        ValueError: Validation, format selection or a required resource failed.
        RuntimeError: A rendering tool failed.
        OSError: An input or output could not be accessed.
    """
    root = Path(root).resolve()
    checks = validate_manuscript(root)
    failures = [c for c in checks if c["status"] == "fail"]
    if failures:
        detail = "; ".join(f"{c['check']}: {c['detail']}" for c in failures)
        raise ValueError(f"manuscript validation failed: {detail}")
    requested = _requested_formats(formats)
    base = (root / MANUSCRIPT_DIR).resolve()
    sections, paths, inputs = _read_inputs(root, base)
    missing = sorted(n for n, digest in inputs["images"].items() if digest is None)
    pandoc = shutil.which("pandoc") if "html" in requested or "pdf" in requested else None
    xelatex = shutil.which("xelatex") if pandoc and "pdf" in requested else None
    if pandoc:
        pandoc = str(Path(pandoc).absolute())
    if xelatex and missing:
        raise ValueError(f"PDF requires missing figure(s): {', '.join(missing)}; {_REPLAY}")

    out = _output_directory(root, output_dir)
    out.mkdir(parents=True, exist_ok=True)
    # Keep the last successful render intact if a converter fails. Only install
    # known artifact names after all conversions and checks, with the receipt last.
    with TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        (stage / _OUTPUTS["md"]).write_bytes(_join_sections(sections.values()).encode("utf-8"))
        title = inputs["title"]
        renderers = {"md": "builtin-concat"}
        pandoc_md = (
            _render_markdown(root, None, sections, paths, inputs["images"])
            if pandoc and (xelatex or "html" in requested)
            else ""
        )
        if "html" in requested:
            html_path = stage / _OUTPUTS["html"]
            if pandoc:
                if missing:
                    pandoc_md = (
                        f"> **Preview:** To generate the missing figures, {_REPLAY}.\n\n"
                        + pandoc_md
                    )
                header = stage / "header.html"
                header.write_text(f"<style>{_STYLE}</style>\n", encoding="utf-8")
                _run_pandoc(
                    pandoc,
                    base,
                    pandoc_md,
                    title,
                    "-t",
                    "html5",
                    "--standalone",
                    "-H",
                    str(header),
                    "-o",
                    str(html_path),
                )
                renderers["html"] = "pandoc"
            else:
                md = _render_markdown(root, out, sections, paths, inputs["images"])
                html_path.write_bytes(_fallback_html(md, title, bool(missing)).encode("utf-8"))
                renderers["html"] = "builtin-html"
        if pandoc and xelatex:
            pdf_path = stage / _OUTPUTS["pdf"]
            _run_pandoc(
                pandoc,
                base,
                pandoc_md,
                title,
                "-o",
                str(pdf_path),
                f"--pdf-engine={Path(xelatex).absolute()}",
                "--pdf-engine-opt=-no-shell-escape",
                "-V",
                "geometry:margin=1in",
                "-V",
                "fontsize=11pt",
            )
            renderers["pdf"] = "pandoc+xelatex"

        manifest: _Manifest = {
            "schema": RENDER_SCHEMA,
            **inputs,
            "outputs": _output_digests(stage, renderers),
            "formats": list(requested),
            "renderers": renderers,
            "skipped": ["pdf"] if "pdf" in requested and not xelatex else [],
        }
        (stage / _MANIFEST).write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        targets = [_output_file(out, name) for name in (*manifest["outputs"], _MANIFEST)]
        sources = {
            (base / name).resolve()
            for name in (*sections, "config.yaml", "references.bib", "README.md")
        } | set(paths.values())
        # Existing aliases may differ in case on a case-insensitive filesystem.
        if sources.intersection(targets) or any(
            target.samefile(source)
            for target in targets
            if target.exists()
            for source in sources
            if source.exists()
        ):
            raise ValueError("render output would overwrite a manuscript source or figure")
        for target in targets:
            (stage / target.name).replace(target)
    return manifest


def _unique_manifest_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate JSON keys even in nested manifest tables."""
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate keys in render manifest")
    return obj


def _manifest_renderers(
    manifest: Mapping[str, object], images: Mapping[str, str | None]
) -> dict[str, str]:
    """Rebuild the expected artifact set from the request and recorded tool availability."""
    if not isinstance(manifest["formats"], list):
        raise ValueError("manifest formats must be a list")
    formats = _requested_formats(manifest["formats"])
    skipped = manifest["skipped"]
    if skipped != [] and (skipped != ["pdf"] or "pdf" not in formats):
        raise ValueError("only a requested PDF may be skipped")
    renderers = manifest["renderers"]
    if not isinstance(renderers, dict):
        raise ValueError("manifest renderers must be a mapping")
    expected = {"md": "builtin-concat"}
    if "html" in formats:
        renderer = renderers.get("html")
        if renderer not in ("builtin-html", "pandoc"):
            raise ValueError("missing or invalid HTML renderer")
        expected["html"] = renderer
    if "pdf" in formats and not skipped:
        if expected.get("html") == "builtin-html":
            raise ValueError("a rendered PDF requires Pandoc for the requested HTML")
        if None in images.values():
            raise ValueError(f"recorded PDF has missing figures; {_REPLAY} and render again")
        expected["pdf"] = "pandoc+xelatex"
    if renderers != expected:
        raise ValueError("manifest renderers do not match formats and skips")
    return expected


def check_manuscript(root: Path, output_dir: Path | None = None) -> list[dict[str, str]]:
    """Check a render receipt offline without invoking tools or rewriting artifacts.

    Args:
        root: Checkout used to render the manuscript.
        output_dir: Artifact directory used for the render.

    Returns:
        Source validation and digest checks, including errors for an invalid receipt.
    """
    checks = []
    try:
        root = Path(root).resolve()
        checks = validate_manuscript(root)
        if any(c["status"] == "fail" for c in checks):
            return checks
        out = _output_directory(root, output_dir)
        mp = _output_file(out, _MANIFEST)
        if not mp.is_file():
            raise ValueError(f"missing {mp} (render first)")
        manifest = json.loads(
            mp.read_text(encoding="utf-8"), object_pairs_hook=_unique_manifest_keys
        )
        base = (root / MANUSCRIPT_DIR).resolve()
        sections, paths, inputs = _read_inputs(root, base)
        required = inputs.keys() | {"schema", "outputs", "formats", "renderers", "skipped"}
        if (
            not isinstance(manifest, dict)
            or manifest.keys() != required
            or manifest["schema"] != RENDER_SCHEMA
        ):
            raise ValueError("invalid or outdated render manifest; render again")

        for key, expected in inputs.items():
            ok = manifest[key] == expected
            checks.append(
                _check(
                    f"manuscript.render.{key}",
                    "required",
                    ok,
                    f"{key} match manifest" if ok else f"stale or invalid {key}; render again",
                )
            )
        renderers = _manifest_renderers(manifest, inputs["images"])
        outputs = _output_digests(out, renderers)
        combined = _join_sections(sections.values()).encode("utf-8")
        ok = (
            manifest["outputs"] == outputs
            and outputs[_OUTPUTS["md"]] == hashlib.sha256(combined).hexdigest()
        )
        if "html" in renderers:
            # Rebuild only the deterministic preview. This also detects a moved
            # preview whose relative image links no longer reach the sources.
            images = inputs["images"]
            md = _render_markdown(root, out, sections, paths, images)
            preview = _fallback_html(md, inputs["title"], None in images.values())
            builtin = (
                hashlib.sha256(preview.encode("utf-8")).hexdigest() == outputs[_OUTPUTS["html"]]
            )
            ok = ok and builtin == (renderers["html"] == "builtin-html")
        checks.append(
            _check(
                "manuscript.render.outputs",
                "required",
                ok,
                "outputs match manifest" if ok else "stale or invalid outputs; render again",
            )
        )
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as e:
        checks.append(_check("manuscript.render.manifest", "required", False, str(e)))
    return checks


def _print(checks: Iterable[Mapping[str, str]]) -> int:
    """Print check diagnostics and return one if a required check failed."""
    failed = 0
    for c in checks:
        mark = {"pass": "PASS", "fail": "FAIL", "warn": "WARN"}.get(
            c["status"], c["status"].upper()
        )
        if c["status"] == "fail":
            failed += 1
        print(f"[{mark}] {c['check']}: {c['detail']}")
    return 1 if failed else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the manuscript command.

    Args:
        argv: Arguments without the program name, defaulting to the process arguments.

    Returns:
        Zero on success, one for failed checks or two for a render error.
    """
    ap = argparse.ArgumentParser(
        description="Validate, render and verify docs/manuscript/ offline."
    )
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--output-dir", type=Path, default=None)
    ap.add_argument(
        "--formats",
        default="md,html",
        help="comma-separated formats (default: md,html); add pdf to request XeLaTeX",
    )
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args(argv)
    if a.validate_only:
        return _print(validate_manuscript(a.root))
    if a.check:
        return _print(check_manuscript(a.root, a.output_dir))
    try:
        m = render_manuscript(
            a.root, a.output_dir, tuple(x.strip() for x in a.formats.split(",") if x.strip())
        )
    except (OSError, ValueError, RuntimeError, yaml.YAMLError) as e:
        print(f"manuscript render failed: {e}", file=sys.stderr)
        return 2
    print(
        f"rendered {m['title']} v{m['version']} -> {m['formats']} (skipped: {','.join(m['skipped']) or 'none'})"
    )
    for n, d in sorted(m["outputs"].items()):
        print(f"  {n}: {d}")
    return 0
