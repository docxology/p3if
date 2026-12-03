# P3IF - Properties, Processes, and Perspectives Inter-Framework

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

P3IF maps relationships across three dimensions. **Properties** describe what matters, **Processes** describe what happens, and **Perspectives** identify whose viewpoint is represented. A relationship can connect two or all three dimensions. P3IF supports modeling, comparing, and visualizing these declarations across frameworks.

## Interchange

The versioned JSON contract gives other tools a stable way to load P3IF data. It retains original IDs, axis-specific attributes, typed relationship endpoints, and declared scores and metadata. `analyze` measures axis coverage, sparse coordinates, and reported scores. `compare` tracks changes between versions of the same framework by exact ID. `audit` distinguishes byte-only changes from changes in declared content and reports structural deltas.

```sh
python -m p3if validate examples/interchange/framework-v1.json
python -m p3if inspect examples/interchange/framework-v1.json
python -m p3if analyze examples/interchange/framework-v1.json
python -m p3if canonicalize examples/interchange/framework-v1.json --output framework.json
```

[Interchange guide](interchange.md) · [Reproducible methods](studies/METHODS.md) · [ScienceResearch audit](studies/scienceresearch-audit.md) · [JSON Schema](../schemas/p3if-interchange-v1.schema.json) · [Citation metadata](../CITATION.cff) · [Example framework](../examples/interchange/framework-v1.json)

The [reviewer study preregistration](studies/reviewer-study-preregistration.md) specifies a two-domain comparison against a stable-ID diff. The [technical pilot](studies/reviewer-study-pilot.md) reports the results and archives the submissions. The [source navigation ablation](studies/navigation-ablation-results.md) reports exact citation accuracy and review effort on a fresh set of revisions.

## 🏗️ **Modular Architecture**

The P3IF codebase follows a modular architecture for maintainability and scalability.

### **Core Packages**
- **`src/p3if/core/`** - Core framework, models, analysis, composition, and orchestration methods with comprehensive error handling.
- **`src/p3if/orchestrators/`** - Thin orchestrators demonstrating flexible composition patterns for domain-specific workflows.
- **`src/p3if/visualization/`** - Advanced visualization and animation system with static, interactive, and portal-based approaches.
- **`src/p3if/utils/`** - Shared utility modules for configuration, performance monitoring, logging, and storage.
- **`src/p3if/data/`** - Domain data management, importers, exporters, and synthetic data generators.
- **`tests/`** - Comprehensive test suite with unit, integration, and visualization tests.
- **`website/`** - Web-based portal and interactive methods with API endpoints.

### **Key Capabilities**
- **🔗 Framework Multiplexing** - Dynamic composition of multiple frameworks.
- **🎭 Thin Orchestrators** - Lightweight, reusable workflow patterns.
- **🎨 Visualization** - 3D animations, interactive portals, and multi-domain analysis.
- **🧪 Testing** - Unified test suite ensures reliability.
- **⚡ Performance** - Caching, concurrency, and memory management.
- **🔬 Validation** - Validation framework with constraint checking.
- **📊 Monitoring** - Real-time performance tracking.
- **🔧 Framework Integration** - Multi-framework composition and conflict resolution.

### **Architecture Overview**

```mermaid
graph TD
    subgraph "User Interface"
        CLI[Scripts & Tools]
        Portal[Web Portal]
    end

    subgraph "Application Layer"
        API[P3IF API Layer]
        Examples[examples/]
    end

    subgraph "Core Logic"
        Core[src/p3if/core/]
        Viz[src/p3if/visualization/]
        Orch[src/p3if/orchestrators/]
    end

    subgraph "Data & Utilities"
        Data[src/p3if/data/]
        Utils[src/p3if/utils/]
    end

    subgraph "Testing"
        Tests[tests/]
    end

    User --> CLI
    User --> Portal
    CLI --> API
    Portal --> API

    API --> Examples
    API --> Core
    API --> Viz

    Examples --> Core
    Examples --> Orch
    Examples --> Viz

    Orch --> Core
    Viz --> Core
    Core --> Data
    Core --> Utils

    Tests --> Core
    Tests --> Viz
    Tests --> Orch
```

## Quick Start

P3IF requires Python 3.13 or later. The tracked CI definition includes the full lint, type, and test gate on Python 3.13 and 3.14. The locked offline interchange workflow also runs on CPython 3.15 on Linux x86-64.

From a source checkout, prepare the locked runtime and check the example snapshot.

```sh
uv sync --locked --no-dev --python 3.15
uv run --no-sync --python 3.15 p3if validate examples/interchange/framework-v1.json
```

The manuscript guide runs the ScienceResearch and synthetic archive examples
in a fresh worktree. The conformance guide describes the separate 16-case
offline evaluation. [Manuscript workflow](manuscript/README.md) · [Interchange conformance](studies/held-out-conformance.md)

```bash
# Clone the repository
git clone https://github.com/docxology/p3if.git
cd p3if

# Install with modern packaging
pip install -e ".[dev,web]"

# Option 1: Use the interactive terminal (recommended)
./interactive_terminal.sh

# Option 2: Run individual commands
# Generate all visualizations and reports
python3 scripts/generate_final_visualizations.py

# Run the comprehensive test suite
python3 scripts/run_all.py

# Run example orchestrators
python3 scripts/run_examples.py

# Validate the system
python3 scripts/validate_system.py
```

## Project Structure

P3IF follows a modern `src/` layout with unified namespace:

```
├── src/p3if/              # Main package
│   ├── core/              # Core framework methods and models
│   │   ├── core.py        # Core operations with custom exceptions
│   │   ├── composition.py # Framework composition and integration
│   │   ├── dimensions.py  # Property, Process, Perspective managers
│   │   ├── orchestration.py # Thin orchestrators and workflow engine
│   │   ├── validation.py  # Validation framework
│   │   ├── caching.py     # Performance optimization and caching
│   │   ├── framework/     # Main P3IFFramework class (package)
│   │   ├── models.py      # Pydantic data models
│   │   ├── exceptions.py  # Custom exception classes
│   │   └── analysis/      # Analysis tools and pattern recognition
│   ├── orchestrators/     # Thin orchestrator examples
│   │   ├── cognitive_security.py    # Information pipeline security
│   │   ├── framework_integration.py # Multi-framework integration
│   │   ├── healthcare_domain.py     # Healthcare domain analysis
│   │   └── integration_examples.py  # Integration examples
│   ├── visualization/     # Advanced visualization system
│   │   ├── base.py        # Base visualizer classes
│   │   ├── interactive/   # Interactive 3D visualizations
│   │   ├── static/        # Static chart and graph generators
│   │   ├── animated/      # Animation and sequence generation
│   │   └── portals/       # Web portal and dashboard systems
│   ├── utils/             # Shared utility modules
│   │   ├── config.py      # Configuration management
│   │   ├── logging.py     # Unified logging system
│   │   ├── performance.py # Performance monitoring
│   │   ├── storage.py     # Data persistence
│   │   └── json.py        # JSON utilities
│   └── data/              # Data management
│       ├── domains.py     # Domain data management
│       ├── importers.py   # Data import utilities
│       ├── exporters.py   # Data export utilities
│       └── synthetic.py   # Synthetic data generation
├── tests/                 # Test suite
│   ├── unit/              # Unit tests for core functionality
│   ├── integration/       # Integration tests
│   ├── visualization/     # Visualization system tests
│   ├── fixtures/          # Test fixtures and helpers
│   └── conftest.py        # Pytest configuration and fixtures
├── examples/              # Usage examples and demonstrations
├── data/                 # Domain data files
│   └── domains/          # Domain-specific data files
├── website/              # Web portal and API
```

## Python Usage

```python
from p3if import P3IFFramework, Property, Process, Perspective
from p3if.core import P3IFCore
from p3if.orchestrators import CognitiveSecurityOrchestrator
from p3if.visualization import InteractiveVisualizer

# Create framework
framework = P3IFFramework()

# Add patterns
prop = Property(name="Security", domain="cybersecurity")
proc = Process(name="Authentication", domain="cybersecurity")
persp = Perspective(name="Technical", domain="cybersecurity", viewpoint="developer")

framework.add_pattern(prop)
framework.add_pattern(proc)
framework.add_pattern(persp)

# Use orchestrators
orchestrator = CognitiveSecurityOrchestrator()
results = orchestrator.execute_analysis()

# Create visualizations
viz = InteractiveVisualizer(framework)
viz.generate_3d_cube_html("output/cube.html")

# Generate the unified interactive dashboard (Overview / 3D Cube / Network / Analytics)
viz.generate_modern_dashboard("output/unified_dashboard.html", title="P3IF Unified Dashboard")
```

### Website

```
├── website/              # Web portal and API
│   ├── app.py           # Main Flask application
│   ├── routes/          # API routes and endpoints
│   ├── static/          # Static assets (CSS, JS, images)
│   ├── templates/       # HTML templates
│   ├── run.py           # Development server
│   └── run_stable.py    # Production server
├── docs/                 # Comprehensive documentation
│   ├── concepts/        # Core concepts and theory
│   ├── technical/       # Technical specifications
│   ├── guides/          # User guides and tutorials
│   ├── tutorials/       # Step-by-step tutorials
│   ├── examples/        # Example implementations
│   ├── api/            # API documentation
│   ├── visualization/  # Visualization documentation
│   └── diagrams/        # Architecture and process diagrams
├── scripts/              # Executable scripts and tools
│   ├── generate_final_visualizations.py # Complete visualization pipeline
│   ├── benchmark_performance.py        # Performance analysis
│   ├── validate_system.py              # System validation
│   ├── setup_development.py           # Development environment setup
│   └── run_all.py                      # Test execution
└── Root Files
    ├── README.md              # Main project overview
    ├── pyproject.toml         # Package configuration
    ├── requirements.txt       # Runtime dependencies
    ├── AGENTS.md              # AI agent development guide
    ├── CONTRIBUTING.md        # Contribution guidelines
    ├── interactive_terminal.sh # Interactive development environment
    └── .cursorrules           # Code organization rules
```

### Key Directories

- **Scripts**: All executable tools are in `scripts/` - see [scripts/README.md](../scripts/README.md)
- **Documentation**: Comprehensive docs in `docs/` - see [docs/README.md](README.md)
- **Core Framework**: Main package implementation in `src/p3if/core/`
- **Orchestrators**: Orchestrator examples in `src/p3if/orchestrators/`
- **Visualization**: Visualization system in `src/p3if/visualization/`
- **Tests**: Test suite in `tests/`
- **Website**: Web interface in `website/`

## Development Resources

### For Developers
- **[Interactive Terminal](../interactive_terminal.sh)** - Full development environment
- **[Setup Script](../scripts/setup_development.py)** - Environment setup
- **[Test Suite](../scripts/run_all.py)** - Comprehensive testing
- **[System Validation](../scripts/validate_system.py)** - Quality checks

### For AI/LLM Development
- [LLM Development Guide](LLM_DEVELOPMENT_GUIDE.md) - AI agent guidelines
- [Project Rules](../.cursorrules) - Code organization standards
- [Interactive Terminal](../interactive_terminal.sh) - AI-friendly interface

## Project Status & Next Actions

**Current state (as of 2026-08-31, verified by `git log --oneline -3` and `cat TODO.md`):** P3IF 2.5.0
roadmap items (A1, Q10-Q14, M1-M3) are complete; the working tree carries one unreleased
CHANGELOG "Unreleased" batch on top of the last tag.

- **Backlog / what to do next (single source of truth):** [TODO.md](roadmap.md)
- **Release history (single source of truth):** [CHANGELOG.md](releases/CHANGELOG.md)
- **Verify status yourself:**
  - Roadmap completion: `grep -c '\[x\]' TODO.md` (all roadmap items checked) and `head -40 CHANGELOG.md` (Unreleased section)
  - Branch state: `git status -sb`
  - Test suite health: `uv run --extra dev pytest tests/ -q` (installs dev deps first: `uv sync --extra dev --extra web`)

If TODO.md shows unchecked items, start there. Do not add a second backlog file — extend TODO.md.

## Documentation

For comprehensive documentation, see the [docs](README.md) directory.

**Quick Access:**
- **[Core Concepts](concepts/P3IF.md)** - P3IF framework fundamentals
- **[Tutorials](tutorials/basic-usage.md)** - Getting started guides
- **[API Reference](api/README.md)** - Framework API documentation
- **[Visualization Guide](visualization/README.md)** - Visualization system
