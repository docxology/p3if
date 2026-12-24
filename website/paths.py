"""Canonical filesystem roots for the P3IF website.

All website routes resolve repository content (docs, domain data, visualization
outputs) from these paths instead of the process working directory, so the
portal behaves the same regardless of where it is started from.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = PROJECT_ROOT / "docs"
OUTPUT_ROOT = PROJECT_ROOT / "outputs"
DOMAINS_ROOT = PROJECT_ROOT / "data" / "domains"
