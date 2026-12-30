"""
P3IF Core Framework

This module contains the main P3IF framework class with performance,
validation, and analysis capabilities.
"""

from typing import Any
from collections.abc import Iterator, Callable
import asyncio
import json
import os
from pathlib import Path
from datetime import datetime, UTC
from collections import defaultdict, Counter
import threading
from concurrent.futures import ThreadPoolExecutor

from .metrics import FrameworkMetrics
from p3if import __version__
from p3if.core.models import (
    Property,
    Process,
    Perspective,
    Relationship,
    BasePattern,
    PatternType,
    PatternCollection,
    MetadataMixin,
)
from p3if.utils.storage import StorageInterface
from p3if.utils.config import Config
from p3if.utils.performance import (
    get_performance_monitor,
    performance_timer,
    performance_context,
    LRUCache,
)
from p3if.utils.logging import get_logger, logged_method


class P3IFFramework(MetadataMixin):
    """
    Enhanced P3IF framework class with improved performance, validation, and analysis.

    This class provides comprehensive functionality for working with P3IF data:
    - Advanced pattern and relationship management
    - Performance-optimized operations with caching
    - Comprehensive validation and quality checks
    - Advanced analysis and metrics
    - Concurrent processing support
    - Enhanced import/export capabilities
    """

    def __init__(
        self, storage_backend: StorageInterface | None = None, config: Config | None = None
    ):
        """
        Initialize an enhanced P3IF framework instance.

        Args:
            storage_backend: Optional storage backend implementation
            config: Optional configuration object
        """
        self.logger = get_logger(__name__)
        self._storage = storage_backend
        self._config = config or Config()

        # Core data structures with thread safety
        self._lock = threading.RLock()
        self._patterns: dict[str, BasePattern] = {}
        self._relationships: dict[str, Relationship] = {}

        # Enhanced indexing for performance
        self._pattern_index: dict[str, dict[str, list[str]]] = {
            "domain": defaultdict(list),
            "type": defaultdict(list),
            "tags": defaultdict(list),
            "status": defaultdict(list),
        }
        self._relationship_index: dict[str, dict[str, list[str]]] = {
            "property": defaultdict(list),
            "process": defaultdict(list),
            "perspective": defaultdict(list),
            "type": defaultdict(list),
            "status": defaultdict(list),
        }

        # Enhanced caching with performance monitoring
        self._metrics_cache: FrameworkMetrics | None = None
        self._metrics_cache_time: datetime | None = None
        self._cache_timeout = 300  # 5 minutes

        # Performance monitoring and optimization
        self._performance_monitor = get_performance_monitor()
        self._local_cache = LRUCache(max_size=500, default_ttl=600)  # 10 minutes
        self._query_cache = LRUCache(max_size=200, default_ttl=300)  # 5 minutes

        # Batch operations for performance
        self._batch_operations: list[Callable] = []
        self._batch_mode = False
        self._batch_size_threshold = 100

        # Thread pool for concurrent operations (optimized)
        self._executor = ThreadPoolExecutor(
            max_workers=min(8, (os.cpu_count() or 4) * 2), thread_name_prefix="p3if"
        )

        # Initialize metadata
        self.metadata = {
            "created_at": datetime.now(UTC),
            "version": __version__,
            "framework_type": "enhanced_p3if",
        }

    def _update_indexes(
        self, pattern: BasePattern | None = None, relationship: Relationship | None = None
    ) -> None:
        """Update internal indexes for fast lookups."""
        with self._lock:
            if pattern:
                # Update pattern indexes
                if pattern.domain:
                    self._pattern_index["domain"][pattern.domain].append(pattern.id)
                self._pattern_index["type"][pattern.type.value].append(pattern.id)
                self._pattern_index["status"][pattern.validation_status].append(pattern.id)

                for tag in pattern.tags:
                    self._pattern_index["tags"][tag].append(pattern.id)

            if relationship:
                # Update relationship indexes
                if relationship.property_id:
                    self._relationship_index["property"][relationship.property_id].append(
                        relationship.id
                    )
                if relationship.process_id:
                    self._relationship_index["process"][relationship.process_id].append(
                        relationship.id
                    )
                if relationship.perspective_id:
                    self._relationship_index["perspective"][relationship.perspective_id].append(
                        relationship.id
                    )

                self._relationship_index["type"][relationship.relationship_type].append(
                    relationship.id
                )
                self._relationship_index["status"][relationship.status].append(relationship.id)

    @logged_method()
    def add_pattern(self, pattern: BasePattern) -> str:
        """
        Add a pattern to the framework with validation and indexing.

        Args:
            pattern: The pattern to add

        Returns:
            The ID of the added pattern

        Raises:
            ValueError: If pattern validation fails or duplicate ID exists
        """
        with self._lock:
            # Validate pattern
            if pattern.id in self._patterns:
                raise ValueError(f"Pattern with ID {pattern.id} already exists")

            # Additional validation
            if pattern.is_deprecated():
                self.logger.warning(f"Adding deprecated pattern: {pattern.name}")

            # Add pattern
            self._patterns[pattern.id] = pattern

            # Update indexes
            self._update_indexes(pattern=pattern)

            # Persist if storage is available
            if self._storage:
                self._storage.save_pattern(pattern)

            # Invalidate cache
            self._invalidate_metrics_cache()

            self.logger.info(f"Added pattern: {pattern.name} ({pattern.id})")
            return pattern.id

    async def add_pattern_async(self, pattern: BasePattern) -> str:
        """Asynchronously add a pattern to the framework."""
        return await asyncio.to_thread(self.add_pattern, pattern)

    def get_pattern(self, pattern_id: str) -> BasePattern | None:
        """
        Retrieve a pattern by ID with fast lookup.

        Args:
            pattern_id: The ID of the pattern to retrieve

        Returns:
            The pattern, or None if not found
        """
        with self._lock:
            return self._patterns.get(pattern_id)

    def get_patterns_by_type(self, pattern_type: str | PatternType) -> list[BasePattern]:
        """
        Retrieve all patterns of a specific type using indexing.

        Args:
            pattern_type: The type of patterns to retrieve

        Returns:
            A list of patterns of the specified type
        """
        with self._lock:
            if isinstance(pattern_type, PatternType):
                pattern_type = pattern_type.value

            pattern_ids = self._pattern_index["type"].get(pattern_type, [])
            return [self._patterns[pid] for pid in pattern_ids if pid in self._patterns]

    def get_patterns_by_domain(self, domain: str) -> list[BasePattern]:
        """
        Retrieve all patterns in a specific domain.

        Args:
            domain: Domain name

        Returns:
            List of patterns in the domain
        """
        with self._lock:
            pattern_ids = self._pattern_index["domain"].get(domain, [])
            return [self._patterns[pid] for pid in pattern_ids if pid in self._patterns]

    def get_patterns_by_tag(self, tag: str) -> list[BasePattern]:
        """
        Retrieve all patterns with a specific tag.

        Args:
            tag: Tag name

        Returns:
            List of patterns with the tag
        """
        with self._lock:
            pattern_ids = self._pattern_index["tags"].get(tag.lower(), [])
            return [self._patterns[pid] for pid in pattern_ids if pid in self._patterns]

    def search_patterns(self, query: str, limit: int = 50) -> list[BasePattern]:
        """
        Search patterns by name, description, or tags.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching patterns
        """
        with self._lock:
            query_lower = query.lower()
            results = []

            for pattern in self._patterns.values():
                # Search in name, description, and tags
                searchable_text = (
                    f"{pattern.name} {pattern.description or ''} {' '.join(pattern.tags)}".lower()
                )

                if query_lower in searchable_text:
                    results.append(pattern)
                    if len(results) >= limit:
                        break

            return results

    def add_relationship(self, relationship: Relationship) -> str:
        """
        Add a relationship with comprehensive validation and indexing.

        Args:
            relationship: The relationship to add

        Returns:
            The ID of the added relationship

        Raises:
            ValueError: If relationship validation fails
        """
        with self._lock:
            # Validate relationship
            if relationship.id in self._relationships:
                raise ValueError(f"Relationship with ID {relationship.id} already exists")

            # Check that connected patterns exist
            for pattern_id in relationship.get_connected_patterns():
                if pattern_id not in self._patterns:
                    raise ValueError(f"Referenced pattern {pattern_id} does not exist")

            # Add relationship
            self._relationships[relationship.id] = relationship

            # Update indexes
            self._update_indexes(relationship=relationship)

            # Persist if storage is available
            if self._storage:
                self._storage.save_relationship(relationship)

            # Invalidate cache
            self._invalidate_metrics_cache()

            self.logger.info(f"Added relationship: {relationship.id}")
            return relationship.id

    async def add_relationship_async(self, relationship: Relationship) -> str:
        """Asynchronously add a relationship to the framework."""
        return await asyncio.to_thread(self.add_relationship, relationship)

    def get_relationship(self, relationship_id: str) -> Relationship | None:
        """
        Retrieve a relationship by ID.

        Args:
            relationship_id: The ID of the relationship to retrieve

        Returns:
            The relationship, or None if not found
        """
        with self._lock:
            return self._relationships.get(relationship_id)

    def get_relationships_by_pattern(self, pattern_id: str) -> list[Relationship]:
        """
        Get all relationships involving a specific pattern.

        Args:
            pattern_id: ID of the pattern

        Returns:
            List of relationships involving the pattern
        """
        with self._lock:
            relationship_ids = (
                self._relationship_index["property"].get(pattern_id, [])
                + self._relationship_index["process"].get(pattern_id, [])
                + self._relationship_index["perspective"].get(pattern_id, [])
            )
            # Deduplicate — same relationship can appear in multiple dimension indexes
            seen = set()
            results = []
            for rid in relationship_ids:
                if rid not in seen and rid in self._relationships:
                    seen.add(rid)
                    results.append(self._relationships[rid])
            return results

    def get_relationships_by_type(self, relationship_type: str) -> list[Relationship]:
        """
        Get all relationships of a specific type.

        Args:
            relationship_type: Type of relationship

        Returns:
            List of relationships of the specified type
        """
        with self._lock:
            relationship_ids = self._relationship_index["type"].get(relationship_type, [])
            return [
                self._relationships[rid] for rid in relationship_ids if rid in self._relationships
            ]

    def get_all_relationships(self) -> list[Relationship]:
        """
        Get all relationships in the framework.

        Returns:
            List of all relationships in the framework
        """
        with self._lock:
            return list(self._relationships.values())

    def get_all_patterns(self) -> list[BasePattern]:
        """
        Get all patterns in the framework.

        Returns:
            List of all patterns in the framework
        """
        with self._lock:
            return list(self._patterns.values())

    def get_all_domains(self) -> set[str]:
        """
        Get all domains present in the framework.

        Returns:
            Set of domain names
        """
        with self._lock:
            return set(self._pattern_index.get("domain", {}).keys())

    def copy(self) -> "P3IFFramework":
        """
        Deep-copy the graph into a new in-memory framework.

        The copy gets fresh indexes, caches and configuration. It does not
        share the source storage backend or write the snapshot to disk.

        Returns:
            A new P3IFFramework instance with copied patterns and relationships
        """
        patterns, relationships = self.snapshot_models()
        new_framework = P3IFFramework()
        for pattern in patterns:
            new_framework.add_pattern(pattern)
        for relationship in relationships:
            new_framework.add_relationship(relationship)

        return new_framework

    def remove_pattern(self, pattern_id: str) -> bool:
        """
        Remove a pattern and all its relationships.

        Args:
            pattern_id: ID of the pattern to remove

        Returns:
            True if pattern was removed, False if not found
        """
        with self._lock:
            if pattern_id not in self._patterns:
                return False

            pattern = self._patterns[pattern_id]

            # Remove all relationships involving this pattern
            relationships_to_remove = self.get_relationships_by_pattern(pattern_id)
            for relationship in relationships_to_remove:
                del self._relationships[relationship.id]

            # Remove from patterns
            del self._patterns[pattern_id]

            # Update indexes (rebuild for simplicity)
            self._rebuild_indexes()

            # Persist changes
            if self._storage:
                self._storage.delete_pattern(pattern_id)
                for relationship in relationships_to_remove:
                    self._storage.delete_relationship(relationship.id)

            # Invalidate cache
            self._invalidate_metrics_cache()

            self.logger.info(f"Removed pattern: {pattern.name} ({pattern_id})")
            return True

    def remove_relationship(self, relationship_id: str) -> bool:
        """
        Remove a relationship.

        Args:
            relationship_id: ID of the relationship to remove

        Returns:
            True if relationship was removed, False if not found
        """
        with self._lock:
            if relationship_id not in self._relationships:
                return False

            del self._relationships[relationship_id]

            # Update indexes (rebuild for simplicity)
            self._rebuild_indexes()

            # Persist changes
            if self._storage:
                self._storage.delete_relationship(relationship_id)

            # Invalidate cache
            self._invalidate_metrics_cache()

            self.logger.info(f"Removed relationship: {relationship_id}")
            return True

    def _rebuild_indexes(self) -> None:
        """Rebuild all indexes from current data."""
        # Clear existing indexes
        for index in self._pattern_index.values():
            index.clear()
        for index in self._relationship_index.values():
            index.clear()

        # Rebuild pattern indexes
        for pattern in self._patterns.values():
            self._update_indexes(pattern=pattern)

        # Rebuild relationship indexes
        for relationship in self._relationships.values():
            self._update_indexes(relationship=relationship)

    def _invalidate_metrics_cache(self) -> None:
        """Invalidate the metrics cache."""
        self._metrics_cache = None
        self._metrics_cache_time = None
        self._local_cache.clear()

    def _validate_framework_quick(self) -> int:
        """Quick validation for basic framework issues."""
        issues = 0

        # Check for relationships referencing non-existent patterns
        for relationship in self._relationships.values():
            connected_patterns = relationship.get_connected_patterns()
            for pattern_id in connected_patterns:
                if pattern_id and pattern_id not in self._patterns:
                    issues += 1

        # Check for patterns with missing required fields
        for pattern in self._patterns.values():
            if not pattern.name or not pattern.domain:
                issues += 1

        return issues

    @performance_timer("add_pattern_batch")
    def add_patterns_batch(self, patterns: list[BasePattern]) -> dict[str, Any]:
        """
        Add multiple patterns in a batch for better performance.

        Args:
            patterns: List of patterns to add

        Returns:
            Dictionary with batch operation results
        """
        successful = 0
        failed = 0
        errors = []

        for pattern in patterns:
            try:
                self.add_pattern(pattern)
                successful += 1
            except Exception as e:
                failed += 1
                errors.append(f"Pattern {pattern.name}: {str(e)}")

        return {
            "successful": successful,
            "failed": failed,
            "errors": errors,
            "total": len(patterns),
        }

    @performance_timer("add_relationship_batch")
    def add_relationships_batch(self, relationships: list[Relationship]) -> dict[str, Any]:
        """
        Add multiple relationships in a batch for better performance.

        Args:
            relationships: List of relationships to add

        Returns:
            Dictionary with batch operation results
        """
        successful = 0
        failed = 0
        errors = []

        for relationship in relationships:
            try:
                self.add_relationship(relationship)
                successful += 1
            except Exception as e:
                failed += 1
                errors.append(f"Relationship {relationship.id}: {str(e)}")

        return {
            "successful": successful,
            "failed": failed,
            "errors": errors,
            "total": len(relationships),
        }

    def get_patterns_by_domain_optimized(self, domain: str) -> list[BasePattern]:
        """Get patterns by domain.

        Delegates to the index-backed :meth:`get_patterns_by_domain`. Kept as a
        thin wrapper for API compatibility; the index lookup is already O(1).
        """
        return self.get_patterns_by_domain(domain)

    def get_patterns_by_type_optimized(self, pattern_type: str) -> list[BasePattern]:
        """Get patterns by type.

        Delegates to the index-backed :meth:`get_patterns_by_type`.
        """
        return self.get_patterns_by_type(pattern_type)

    def search_patterns_optimized(self, query: str, limit: int = 100) -> list[BasePattern]:
        """Search patterns by query, limited to ``limit`` results."""
        return self.search_patterns(query)[:limit]

    def get_performance_stats(self) -> dict[str, Any]:
        """Get performance statistics for the framework."""
        return {
            "cache_stats": {
                "local_cache": self._local_cache.stats(),
                "query_cache": self._query_cache.stats(),
            },
            "index_stats": {
                "pattern_index_size": sum(
                    len(ids) for ids in self._pattern_index.get("domain", {}).values()
                ),
                "relationship_index_size": sum(
                    len(ids) for dim in self._relationship_index.values() for ids in dim.values()
                ),
            },
            "memory_usage": len(self._patterns) + len(self._relationships),
        }

    # Enhanced get_metrics method with performance optimizations
    def get_metrics(self, force_refresh: bool = False) -> FrameworkMetrics:
        """
        Get comprehensive framework metrics with enhanced caching.

        Args:
            force_refresh: Force refresh of cached metrics

        Returns:
            FrameworkMetrics object
        """
        with self._lock:
            now = datetime.now(UTC)

            # Check cache validity
            if (
                not force_refresh
                and self._metrics_cache
                and self._metrics_cache_time
                and (now - self._metrics_cache_time).seconds < self._cache_timeout
            ):
                return self._metrics_cache

            # Try local cache first
            cache_key = f"metrics_{len(self._patterns)}_{len(self._relationships)}"
            cached_metrics = self._local_cache.get(cache_key)
            if cached_metrics and not force_refresh:
                self._metrics_cache = cached_metrics
                self._metrics_cache_time = now
                return cached_metrics  # type: ignore[no-any-return]

        # Calculate metrics with performance monitoring
        with performance_context("metrics_calculation"):
            metrics = self._calculate_metrics_internal()

        # Cache the result
        with self._lock:
            self._metrics_cache = metrics
            self._metrics_cache_time = now
            self._local_cache.put(cache_key, metrics)

        return metrics

    def _calculate_metrics_internal(self) -> FrameworkMetrics:
        """Internal method to calculate metrics efficiently."""
        total_patterns = len(self._patterns)
        total_relationships = len(self._relationships)

        # Use indexes for faster counting
        pattern_types_count: Counter = Counter()
        for ptype, pattern_ids in self._pattern_index.get("type", {}).items():
            pattern_types_count[ptype] = len(pattern_ids)

        # Domain count using index
        domain_count = len(self._pattern_index.get("domain", {}))

        # Relationship metrics
        strengths: list[float] = []
        confidences: list[float] = []
        relationship_types_count: Counter = Counter()

        for rel in self._relationships.values():
            strengths.append(rel.strength)
            confidences.append(rel.confidence)
            relationship_types_count[rel.relationship_type] += 1

        avg_strength = sum(strengths) / len(strengths) if strengths else 0.0
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        # Orphaned patterns using set operations for efficiency
        all_pattern_ids = set(self._patterns.keys())
        connected_pattern_ids = set()

        # Use relationship index for faster lookup
        for pattern_id in all_pattern_ids:
            if (
                pattern_id in self._relationship_index.get("property", {})
                or pattern_id in self._relationship_index.get("process", {})
                or pattern_id in self._relationship_index.get("perspective", {})
            ):
                connected_pattern_ids.add(pattern_id)

        orphaned_patterns = len(all_pattern_ids - connected_pattern_ids)

        # Deprecated patterns
        deprecated_patterns = sum(1 for p in self._patterns.values() if p.is_deprecated())

        # Validation issues (simplified)
        validation_issues = self._validate_framework_quick()

        return FrameworkMetrics(
            total_patterns=total_patterns,
            total_relationships=total_relationships,
            average_relationship_strength=avg_strength,
            average_confidence=avg_confidence,
            domain_count=domain_count,
            pattern_types_count=dict(pattern_types_count),
            relationship_types_count=dict(relationship_types_count),
            orphaned_patterns=orphaned_patterns,
            deprecated_patterns=deprecated_patterns,
            validation_issues=validation_issues,
        )

    def get_pattern_collection(self) -> PatternCollection:
        """
        Get all patterns as a PatternCollection.

        Returns:
            PatternCollection with all patterns organized by type
        """
        with self._lock:
            properties = [p for p in self._patterns.values() if isinstance(p, Property)]
            processes = [p for p in self._patterns.values() if isinstance(p, Process)]
            perspectives = [p for p in self._patterns.values() if isinstance(p, Perspective)]

            return PatternCollection(
                properties=properties, processes=processes, perspectives=perspectives
            )

    def snapshot_models(self) -> tuple[list[BasePattern], list[Relationship]]:
        """Copy the patterns and relationships under one framework lock.

        Returns:
            Detached model copies from the same framework state.
        """
        with self._lock:
            return (
                [pattern.model_copy(deep=True) for pattern in self._patterns.values()],
                [
                    relationship.model_copy(deep=True)
                    for relationship in self._relationships.values()
                ],
            )

    def export_to_json(
        self, file_path: str | None = None, include_metadata: bool = True
    ) -> str | None:
        """
        Export the framework data to JSON with enhanced metadata.

        Args:
            file_path: Optional path to write the JSON to
            include_metadata: Include export metadata

        Returns:
            If file_path is None, returns the JSON string
        """
        with self._lock:
            data = {
                "patterns": [p.model_dump(by_alias=True) for p in self._patterns.values()],
                "relationships": [
                    r.model_dump(by_alias=True) for r in self._relationships.values()
                ],
                "framework_metadata": (
                    {
                        "exported_at": datetime.now(UTC).isoformat(),
                        "framework_version": __version__,
                        "total_patterns": len(self._patterns),
                        "total_relationships": len(self._relationships),
                        "exporter": "p3if-enhanced",
                    }
                    if include_metadata
                    else None
                ),
            }

            def custom_serializer(obj: Any) -> Any:
                """Custom JSON serializer for datetime and other objects."""
                if hasattr(obj, "isoformat"):
                    return obj.isoformat()
                elif hasattr(obj, "__dict__"):
                    return obj.__dict__
                return str(obj)

            if file_path:
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False, default=custom_serializer)
                self.logger.info(f"Exported framework to {file_path}")
                return None
            else:
                return json.dumps(data, indent=2, ensure_ascii=False, default=custom_serializer)

    def import_from_json(
        self, json_data: str | Path | dict, validate: bool = True
    ) -> dict[str, int]:
        """
        Import framework data from JSON with enhanced validation.

        Args:
            json_data: JSON string, file path, or dict
            validate: Whether to validate imported data

        Returns:
            Dictionary with import statistics
        """
        with self._lock:
            # Load data from various sources
            if isinstance(json_data, Path):
                with open(json_data, encoding="utf-8") as f:
                    data = json.load(f)
            elif isinstance(json_data, dict):
                data = json_data
            elif isinstance(json_data, str):
                stripped = json_data.strip()
                if stripped.startswith(("{", "[")):
                    # JSON string
                    data = json.loads(json_data)
                else:
                    # File path
                    with open(json_data, encoding="utf-8") as f:
                        data = json.load(f)
            else:
                raise ValueError("Invalid JSON data format")

            # Import patterns
            patterns_imported = 0
            relationships_imported = 0

            # Import patterns first
            for pattern_data in data.get("patterns", []):
                try:
                    # Determine pattern type and class
                    pattern_type = pattern_data.get("type")
                    pattern: BasePattern
                    if pattern_type == "property":
                        pattern = Property(**pattern_data)
                    elif pattern_type == "process":
                        pattern = Process(**pattern_data)
                    elif pattern_type == "perspective":
                        pattern = Perspective(**pattern_data)
                    else:
                        self.logger.warning(f"Unknown pattern type: {pattern_type}")
                        continue

                    # Add pattern (this will handle validation and indexing)
                    self.add_pattern(pattern)
                    patterns_imported += 1

                except Exception as e:
                    self.logger.error(f"Failed to import pattern: {e}")
                    if validate:
                        raise

            # Import relationships
            for rel_data in data.get("relationships", []):
                try:
                    relationship = Relationship(**rel_data)
                    self.add_relationship(relationship)
                    relationships_imported += 1

                except Exception as e:
                    self.logger.error(f"Failed to import relationship: {e}")
                    if validate:
                        raise

            # Rebuild indexes to ensure consistency
            self._rebuild_indexes()

            # Invalidate cache
            self._invalidate_metrics_cache()

            self.logger.info(
                f"Imported {patterns_imported} patterns and {relationships_imported} relationships"
            )

            return {
                "patterns_imported": patterns_imported,
                "relationships_imported": relationships_imported,
            }

    def hot_swap_dimension(
        self, old_dimension: str | PatternType, new_dimension: str | PatternType
    ) -> int:
        """
        Move existing IDs to an empty dimension across all relationships.

        This changes the role of each endpoint, preserving its pattern ID.
        Moving a dimension to itself is a no-op. All affected relationships
        are checked before any changes are made.

        Args:
            old_dimension: The dimension to replace
            new_dimension: The dimension to use as replacement

        Returns:
            Number of relationships modified

        Raises:
            ValueError: If a dimension is invalid, a target is occupied, or
                a resulting relationship would lack two valid endpoints.
        """
        with self._lock:
            if isinstance(old_dimension, PatternType):
                old_dimension = old_dimension.value
            elif hasattr(old_dimension, "type") and isinstance(
                getattr(old_dimension, "type", None), PatternType
            ):
                old_dimension = old_dimension.type.value

            if isinstance(new_dimension, PatternType):
                new_dimension = new_dimension.value
            elif hasattr(new_dimension, "type") and isinstance(
                getattr(new_dimension, "type", None), PatternType
            ):
                new_dimension = new_dimension.type.value

            if old_dimension not in ["property", "process", "perspective"]:
                raise ValueError(f"Invalid dimension: {old_dimension}")
            if new_dimension not in ["property", "process", "perspective"]:
                raise ValueError(f"Invalid dimension: {new_dimension}")

            if old_dimension == new_dimension:
                return 0

            old_attr = f"{old_dimension}_id"
            new_attr = f"{new_dimension}_id"

            moves: list[tuple[Relationship, str]] = []
            for relationship in self._relationships.values():
                old_value = getattr(relationship, old_attr)
                if old_value is None:
                    continue
                if getattr(relationship, new_attr) is not None:
                    raise ValueError(f"Relationship {relationship.id} already has a {new_attr}")

                # Moving to an empty slot preserves exactly these endpoints.
                connected = relationship.get_connected_patterns()
                if len(connected) < 2:
                    raise ValueError("A relationship must connect at least two dimensions")
                for pattern_id in connected:
                    if pattern_id not in self._patterns:
                        raise ValueError(f"Referenced pattern {pattern_id} does not exist")
                moves.append((relationship, old_value))

            for relationship, old_value in moves:
                # Set the target first to satisfy assignment validation throughout.
                setattr(relationship, new_attr, old_value)
                setattr(relationship, old_attr, None)
                relationship.updated_at = datetime.now(UTC)

            modified_count = len(moves)
            if modified_count:
                self._rebuild_indexes()
                self._invalidate_metrics_cache()

            self.logger.info(
                f"Hot-swapped {modified_count} relationships from {old_dimension} to {new_dimension}"
            )
            return modified_count

    def multiplex_frameworks(
        self, external_framework: dict[str, list[dict[str, Any]]]
    ) -> dict[str, dict[str, int]]:
        """
        Integrate patterns from an external framework with advanced conflict resolution.

        Args:
            external_framework: Dictionary containing patterns to integrate

        Returns:
            Dictionary with integration statistics
        """
        with self._lock:
            integrated = {"property": 0, "process": 0, "perspective": 0}
            skipped = {"property": 0, "process": 0, "perspective": 0}

            for dimension, items in external_framework.items():
                if dimension not in ["property", "process", "perspective"]:
                    self.logger.warning(f"Skipping unknown dimension: {dimension}")
                    continue

                dimension_class = {
                    "property": Property,
                    "process": Process,
                    "perspective": Perspective,
                }[dimension]

                for item_data in items:
                    try:
                        # Check if item already exists (by name and domain)
                        existing_items = [
                            p
                            for p in self._patterns.values()
                            if (
                                p.type.value == dimension
                                and p.name == item_data.get("name")
                                and p.domain == item_data.get("domain")
                            )
                        ]

                        if existing_items:
                            # Pattern exists - update it
                            existing = existing_items[0]
                            # Update fields while preserving ID and timestamps
                            for key, value in item_data.items():
                                if key not in ["id", "created_at"] and hasattr(existing, key):
                                    setattr(existing, key, value)
                            existing.updated_at = datetime.now(UTC)
                            skipped[dimension] += 1
                        else:
                            # Create new pattern
                            pattern = dimension_class(**item_data)
                            self.add_pattern(pattern)
                            integrated[dimension] += 1

                    except Exception as e:
                        self.logger.error(f"Failed to integrate {dimension} item: {e}")
                        continue

            # Rebuild indexes and invalidate cache
            self._rebuild_indexes()
            self._invalidate_metrics_cache()

            self.logger.info(
                f"Integrated {integrated} new patterns, updated {skipped} existing patterns"
            )
            return {"integrated": integrated, "skipped": skipped}

    def clear(self) -> None:
        """Clear all patterns and relationships with proper cleanup."""
        with self._lock:
            self._patterns.clear()
            self._relationships.clear()

            # Clear indexes
            for index in self._pattern_index.values():
                index.clear()
            for index in self._relationship_index.values():
                index.clear()

            # Clear caches
            self._invalidate_metrics_cache()

            # Clear storage
            if self._storage:
                self._storage.clear()

            self.logger.info("Framework cleared")

    def get_summary_statistics(self) -> dict[str, Any]:
        """
        Get comprehensive summary statistics for the framework.

        Returns:
            Dictionary containing detailed statistics
        """
        metrics = self.get_metrics()

        with self._lock:
            # Domain analysis
            domain_stats: dict[str, int] = defaultdict(int)
            for pattern in self._patterns.values():
                if pattern.domain:
                    domain_stats[pattern.domain] += 1

            # Tag analysis
            all_tags: Counter = Counter()
            for pattern in self._patterns.values():
                all_tags.update(pattern.tags)

            # Relationship analysis
            bidirectional_count = sum(1 for r in self._relationships.values() if r.bidirectional)
            unidirectional_count = len(self._relationships) - bidirectional_count

            # Quality metrics
            quality_scores = [p.quality_score for p in self._patterns.values()]
            avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.0

            return {
                "overview": {
                    "total_patterns": metrics.total_patterns,
                    "total_relationships": metrics.total_relationships,
                    "domains": metrics.domain_count,
                    "avg_relationship_strength": metrics.average_relationship_strength,
                    "avg_confidence": metrics.average_confidence,
                },
                "patterns": {
                    "by_type": metrics.pattern_types_count,
                    "orphaned": metrics.orphaned_patterns,
                    "deprecated": metrics.deprecated_patterns,
                    "avg_quality_score": avg_quality,
                },
                "relationships": {
                    "by_type": metrics.relationship_types_count,
                    "bidirectional": bidirectional_count,
                    "unidirectional": unidirectional_count,
                },
                "domains": dict(domain_stats),
                "tags": dict(all_tags.most_common(20)),  # Top 20 tags
                "validation": {"issues": metrics.validation_issues},
            }

    def validate_framework(self) -> dict[str, Any]:
        """
        Validate the framework for consistency and quality issues.

        Returns:
            Dictionary containing validation results
        """
        with self._lock:
            issues = []
            warnings = []

            # Check for orphaned patterns
            all_pattern_ids = set(self._patterns.keys())
            connected_pattern_ids = set()
            for relationship in self._relationships.values():
                connected_pattern_ids.update(relationship.get_connected_patterns())

            orphaned = all_pattern_ids - connected_pattern_ids
            if orphaned:
                issues.append(f"Found {len(orphaned)} orphaned patterns")

            # Check for patterns with no relationships
            isolated_patterns = [
                pid for pid in all_pattern_ids if not self.get_relationships_by_pattern(pid)
            ]
            if isolated_patterns:
                warnings.append(f"Found {len(isolated_patterns)} patterns with no relationships")

            # Check for deprecated patterns
            deprecated = [p for p in self._patterns.values() if p.is_deprecated()]
            if deprecated:
                warnings.append(f"Found {len(deprecated)} deprecated patterns")

            # Check relationship validity
            invalid_relationships = []
            for relationship in self._relationships.values():
                connected = relationship.get_connected_patterns()
                # Check if all connected patterns exist in the framework
                missing_patterns = [pid for pid in connected if pid not in self._patterns]
                if missing_patterns:
                    invalid_relationships.append(relationship.id)

            if invalid_relationships:
                issues.append(
                    f"Found {len(invalid_relationships)} relationships with no connections"
                )

            return {
                "valid": len(issues) == 0,
                "issues": issues,
                "warnings": warnings,
                "statistics": {
                    "orphaned_patterns": len(orphaned),
                    "isolated_patterns": len(isolated_patterns),
                    "deprecated_patterns": len(deprecated),
                    "invalid_relationships": len(invalid_relationships),
                },
            }

    def __len__(self) -> int:
        """Return the total number of patterns in the framework."""
        return len(self._patterns)

    def __contains__(self, pattern_id: str) -> bool:
        """Check if a pattern exists in the framework."""
        return pattern_id in self._patterns

    def __iter__(self) -> Iterator[BasePattern]:
        """Iterate over all patterns in the framework."""
        return iter(self._patterns.values())

    def __repr__(self) -> str:
        return (
            f"P3IFFramework(patterns={len(self._patterns)}, "
            f"relationships={len(self._relationships)}, "
            f"domains={len(self._pattern_index.get('domain', {}))})"
        )

    def __del__(self) -> None:
        """Cleanup when framework is destroyed."""
        if hasattr(self, "_executor"):
            self._executor.shutdown(wait=False)
