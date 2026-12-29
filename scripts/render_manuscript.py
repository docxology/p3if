#!/usr/bin/env python3
"""Render a checkout with the local P3IF manuscript tools.

Run python scripts/render_manuscript.py --root . for a Markdown and HTML
preview. Keep the historical script imports available to existing callers.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from p3if.manuscript import (
    DEFAULT_OUTPUT_DIR,
    MANUSCRIPT_DIR,
    RENDER_SCHEMA,
    SOURCE_DATE_EPOCH,
    check_manuscript,
    main,
    render_manuscript,
    validate_manuscript,
)

if __name__ == "__main__":
    raise SystemExit(main())
