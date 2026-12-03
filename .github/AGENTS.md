# AGENTS.md — `.github/`

GitHub-side configuration only: `workflows/` holds the repository's CI definition.
Nothing in this folder runs on your machine, and no local command reads it.

- [`workflows/ci.yml`](workflows/ci.yml) defines the repository's CI gate for
  pushes and pull requests to `main`. It configures a lock check, a frozen
  sync, and `ruff`, `black --check`, `mypy`, `pytest`, and `uv build` on
  Python 3.13, 3.14, and 3.15.2. Use these commands for local checks.
- Third-party actions are pinned to reviewed commit SHAs (2026-11-02). Keep the pin
  when editing: a floating tag is a supply-chain change, not a convenience.
- There is no deployment, release, docs-build, or scheduled job here, and the
  coverage upload is advisory (`fail_ci_if_error: false`) — a green run proves
  nothing about coverage and publishes nothing.
- Check GitHub settings for the hosted workflow state, branch protection, and
  required checks.

Local conventions are in the [root guide](../AGENTS.md); the workflow file itself is
the authority on what CI runs.
