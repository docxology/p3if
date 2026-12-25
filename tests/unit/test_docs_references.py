"""Regression checks for script paths and flags referenced in documentation."""

import ast
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_ROOT = REPO_ROOT / "docs"
SCRIPT_REF = re.compile(r"scripts/[A-Za-z0-9_./-]+\.py")
FLAG = re.compile(r"--[A-Za-z0-9-]+")


def _documentation_files():
    return sorted(DOCS_ROOT.rglob("*.md"))


def test_documented_script_paths_exist():
    """Every repository script path named in docs must exist."""
    missing = []
    for doc in _documentation_files():
        for line_number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), start=1):
            if "template_dir" in line:
                continue
            for match in SCRIPT_REF.findall(line):
                if not (REPO_ROOT / match).exists():
                    missing.append(f"{doc.relative_to(REPO_ROOT)}:{line_number}: {match}")
    assert not missing, "Documented scripts are missing:\n" + "\n".join(missing)


def _valid_visualization_flags():
    script = REPO_ROOT / "scripts" / "generate_final_visualizations.py"
    tree = ast.parse(script.read_text(encoding="utf-8"))
    flags = {"--help"}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_argument"
        ):
            for argument in node.args:
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                    if argument.value.startswith("--"):
                        flags.add(argument.value)
    return flags


def test_documented_visualization_flags_are_supported():
    """Commands for generate_final_visualizations.py must use supported flags."""
    valid_flags = _valid_visualization_flags()
    unsupported = []
    for doc in _documentation_files():
        text = doc.read_text(encoding="utf-8").replace("\\\n", " ")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if "generate_final_visualizations.py" not in line:
                continue
            for flag in FLAG.findall(line):
                if flag not in valid_flags:
                    unsupported.append(f"{doc.relative_to(REPO_ROOT)}:{line_number}: {flag}")
    assert not unsupported, "Documented visualization flags are unsupported:\n" + "\n".join(
        unsupported
    )
