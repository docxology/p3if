"""Repository-standard contract tests for p3if.

These tests run without the scientific stack. The compliance job and locked
development environment include PyYAML for the profile parsing check.
"""

from __future__ import annotations

import json
import re
import tomllib
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MANUSCRIPT = ROOT / "docs" / "manuscript"
PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}|<<[A-Z][A-Z0-9_]+>>")


def _yaml_block(text: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:[ \t]*\n((?:[ \t]+.*\n|\n)*)", text, re.MULTILINE)
    return match.group(1) if match else ""


def _config_files(text: str) -> list[str]:
    return re.findall(r"^\s*-\s*(\S+)\s*$", _yaml_block(text, "files"), re.MULTILINE)


def _paper_version(text: str) -> str | None:
    match = re.search(
        r'^\s+version:\s*["\']?([^"\'\s#]+)', _yaml_block(text, "paper"), re.MULTILINE
    )
    return match.group(1) if match else None


def test_required_standard_surfaces_exist() -> None:
    for rel in (
        "README.md",
        "LICENSE",
        "CITATION.cff",
        "CHANGELOG.md",
        "AGENTS.md",
        "CONTRIBUTING.md",
        "pyproject.toml",
        "codemeta.json",
        "compliance_profile.yaml",
        "run.sh",
        "docs/README.md",
        "docs/documentation-index.md",
        "docs/repository-standard.md",
        "docs/verification.md",
        "docs/manuscript/README.md",
        "docs/manuscript/config.yaml",
        "docs/manuscript/references.bib",
        "docs/api/README.md",
        "docs/api/index.md",
        "docs/releases/v2.5.0.md",
    ):
        path = ROOT / rel
        assert path.is_file() and path.stat().st_size > 0, rel
    assert len(sorted((ROOT / "docs" / "guides").glob("*.md"))) >= 2
    assert len(sorted((ROOT / "docs" / "releases").glob("*.md"))) >= 1
    assert (ROOT / "docs" / "manuscript" / "figures").is_dir()
    assert any((ROOT / ".github" / "workflows").glob("*.yml"))


def test_compliance_profile_parses_as_yaml() -> None:
    """The profile must parse with its license description intact."""
    yaml = pytest.importorskip("yaml")
    profile = yaml.safe_load((ROOT / "compliance_profile.yaml").read_text(encoding="utf-8"))
    assert profile["standard"] == "docxology-public-repository-standard"
    assert (
        profile["license"] == "MIT (root LICENSE; CITATION.cff license: MIT; pyproject license MIT)"
    )


def test_manuscript_publication_keeps_the_previous_release_separate() -> None:
    import yaml

    source = (MANUSCRIPT / "config.yaml").read_text(encoding="utf-8")
    assert len(re.findall(r"^publication:", source, re.MULTILINE)) == 1
    config = yaml.safe_load(source)
    publication = config["publication"]
    assert publication["release_status"] == "unreleased"
    assert publication["last_published_version"] == "2.5.0"
    assert publication["last_published_version"] != config["paper"]["version"]
    assert publication["github_repository"] == "docxology/p3if"
    assert publication["repository_url"] == "https://github.com/docxology/p3if"


def test_manuscript_config_lists_real_placeholder_free_sections() -> None:
    config_text = (MANUSCRIPT / "config.yaml").read_text(encoding="utf-8")
    files = _config_files(config_text)
    assert files == [
        "00_abstract.md",
        "01_background.md",
        "02_methods.md",
        "03_results.md",
        "04_discussion.md",
        "99_references.md",
    ]
    for name in files:
        section = MANUSCRIPT / name
        assert section.is_file() and section.stat().st_size > 0, name
        assert not PLACEHOLDER.search(section.read_text(encoding="utf-8")), name
    assert _paper_version(config_text) == (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    bib = (MANUSCRIPT / "references.bib").read_text(encoding="utf-8")
    assert "@techreport{rfc8259," in bib
    assert "10.17487/RFC8259" in bib


def test_version_is_consistent_across_metadata() -> None:
    expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"\d{4}\.\d{2}\.\d{2}(?:\.[1-9]\d*)?", expected)
    date.fromisoformat("-".join(expected.split(".")[:3]))
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    normalized = ".".join(str(int(part)) for part in expected.split("."))
    assert [pkg["version"] for pkg in lock["package"] if pkg["name"] == "p3if"] == [normalized]
    assert json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))["version"] == expected
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["name"] == "p3if"
    assert pyproject["project"]["version"] == expected
    init = (ROOT / "src" / "p3if" / "__init__.py").read_text(encoding="utf-8")
    assert re.search(rf'^__version__\s*=\s*["\']{re.escape(expected)}["\']', init, re.MULTILINE)
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(rf'^version:\s*"?{re.escape(expected)}"?$', citation, re.MULTILINE)
    assert re.search(r"^license:\s*MIT\s*$", citation, re.MULTILINE)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    numbered = [
        m.group(1).strip()
        for m in re.finditer(r"^##\s+\[?([^\]\s]+)\]?", changelog, re.MULTILINE)
        if m.group(1).strip().lower() != "unreleased"
    ]
    assert numbered[0] == expected
    if f"## [{expected}] (planned)" in changelog:
        assert not re.search(r"^date-released:", citation, re.MULTILINE)
    assert "## [Unreleased]" in changelog
    codemeta = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))
    assert codemeta["version"] == expected
    assert codemeta["dateModified"] == "-".join(expected.split(".")[:3])
    assert codemeta["codeRepository"] == "https://github.com/docxology/p3if"
    assert _paper_version((MANUSCRIPT / "config.yaml").read_text(encoding="utf-8")) == expected


def test_readme_license_and_existing_contribution_guide() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    for token in ("docs/", "test", "license", "citation"):
        assert token in readme, token
    assert "MIT License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert (ROOT / "docs" / "contributing.md").is_file()
    assert "docs/contributing.md" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
