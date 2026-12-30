# P3IF

P3IF describes systems through Properties, Processes, and Perspectives.
Use its Python API and command-line tools to validate snapshots, count
declared relationships, compare revisions, and visualize changes.

- [Read the package guide](docs/package-guide.md) for installation and usage.
- [Browse the documentation](docs/README.md) and [versioned interchange](docs/interchange.md).
- [Build the manuscript](docs/manuscript/README.md) from the shipped domain and synthetic archive fixture. The fixture checks archive handling and does not measure external systems.

Requires Python 3.13 or newer. [Release history](docs/releases/CHANGELOG.md) · [MIT License](LICENSE)

## Testing

The pytest suite covers the core framework, interchange CLI and schemas, analysis, visualization, and repository-standard contract checks. Run it with the locked environment (see [docs/verification.md](docs/verification.md)):

```bash
uv sync --frozen
uv run --no-sync pytest tests/ -n 2
```

The repository-standard checks also validate the manuscript in [docs/manuscript/config.yaml](docs/manuscript/config.yaml), render it offline, and verify version `2026.12.29` consistency. See [docs/verification.md](docs/verification.md) for exact commands and [docs/guides/testing.md](docs/guides/testing.md) for the test layout.

## Citation

See [CITATION.cff](CITATION.cff) for citation metadata, including version `2026.12.29`, the MIT license, and the repository code URL. Cite the software with the metadata in `CITATION.cff`.
