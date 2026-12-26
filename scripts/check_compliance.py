#!/usr/bin/env python3
"""Run the authoritative docxology public-repository compliance audit.

Requires a checkout of docxology/template_docxology_public named by the
DOCXOLOGY_STANDARD_ROOT environment variable; see docs/verification.md.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    configured = os.environ.get("DOCXOLOGY_STANDARD_ROOT", "")
    standard = Path(configured).expanduser() if configured else None
    if standard is None or not (standard / "src" / "template_docxology_public" / "compliance.py").is_file():
        print(
            "DOCXOLOGY_STANDARD_ROOT must point at a docxology/template_docxology_public checkout "
            "(see docs/verification.md)",
            file=sys.stderr,
        )
        return 2
    sys.path.insert(0, str(standard / "src"))
    from template_docxology_public.compliance import audit_repo, format_markdown, json_dump  # noqa: E402

    report = audit_repo(args.root)
    print(json_dump(report) if args.as_json else format_markdown(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
