# Standalone guide

P3IF is a Python 3.13+ package (`src/p3if/`) with CLI tools, validation/counting/comparison APIs, and a manuscript pipeline.

```bash
uv sync --locked
uv run --no-sync pytest tests/ --cov=p3if --cov-report=term-missing
uv run --no-sync python scripts/validate_snapshot.py --help
```

See [docs/README.md](docs/README.md), [docs/package-guide.md](docs/package-guide.md), and [docs/manuscript/README.md](docs/manuscript/README.md).
