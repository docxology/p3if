"""
P3IF: Properties, Processes, and Perspectives Inter-Framework

A sophisticated meta-framework for integrating, analyzing, and visualizing
complex data relationships across multiple domains.
"""

from importlib import import_module as _import_module
from typing import TYPE_CHECKING as _TYPE_CHECKING

__version__ = "2026.12.29"

# Keep the manuscript CLI usable with PyYAML alone. Static consumers still
# see the original re-exports, and runtime access loads the real classes.
if _TYPE_CHECKING:
    from p3if.core import (
        P3IFFramework,
        P3IFCore,
        FrameworkBuilder,
        BasePattern,
        Property,
        Process,
        Perspective,
        Relationship,
        PatternType,
        PatternCollection,
        ThinOrchestrator,
        OrchestrationStep,
        OrchestratorType,
        CompositionEngine,
        FrameworkAdapter,
        ValidationEngine,
        ValidationRule,
        CacheManager,
        CacheStrategy,
    )
    from p3if.data import DomainManager, SyntheticDataGenerator, DomainData

__all__ = [
    "P3IFFramework",
    "P3IFCore",
    "FrameworkBuilder",
    "BasePattern",
    "Property",
    "Process",
    "Perspective",
    "Relationship",
    "PatternType",
    "PatternCollection",
    "ThinOrchestrator",
    "OrchestrationStep",
    "OrchestratorType",
    "CompositionEngine",
    "FrameworkAdapter",
    "ValidationEngine",
    "ValidationRule",
    "CacheManager",
    "CacheStrategy",
    "DomainManager",
    "SyntheticDataGenerator",
    "DomainData",
]


def __getattr__(name: str) -> object:
    """Load a framework export on first access, preserving its identity."""
    if name in {"core", "data", "utils"}:
        return _import_module(f"p3if.{name}")
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = (
        "p3if.data"
        if name in {"DomainManager", "SyntheticDataGenerator", "DomainData"}
        else "p3if.core"
    )
    value = getattr(_import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """Include lazy exports and the previously eager subpackages in dir(p3if)."""
    return sorted(set(globals()) | set(__all__) | {"core", "data", "utils"})
