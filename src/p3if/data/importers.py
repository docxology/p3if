"""
P3IF Data Importers

This module provides functions for importing P3IF data from various file formats.
"""

import csv
import json
import logging
from pathlib import Path

from p3if.core.framework import P3IFFramework
from p3if.core.models import (
    BasePattern,
    Property,
    Process,
    Perspective,
    Relationship,
    RelationshipStrength,
    ConfidenceScore,
)

logger = logging.getLogger(__name__)


def import_from_json(
    file_path: str | Path, framework: P3IFFramework | None = None
) -> P3IFFramework:
    """
    Import P3IF data from a JSON file.

    Args:
        file_path: Path to the JSON file
        framework: Existing framework to import into (creates new one if None)

    Returns:
        P3IFFramework with imported data
    """
    if framework is None:
        framework = P3IFFramework()

    file_path = Path(file_path)
    logger.info(f"Importing P3IF data from JSON: {file_path}")

    try:
        with open(file_path) as f:
            data = json.load(f)

        # Import patterns with correct type mapping
        type_mapping = {
            "properties": ("property", Property),
            "processes": ("process", Process),
            "perspectives": ("perspective", Perspective),
        }

        for pattern_type, (singular_type, PatternClass) in type_mapping.items():
            if pattern_type in data:
                for pattern_data in data[pattern_type]:
                    # Create the pattern object
                    pattern = PatternClass(**pattern_data)

                    # Add to framework
                    framework.add_pattern(pattern)

        # Import relationships
        if "relationships" in data:
            for rel_data in data["relationships"]:
                relationship = Relationship(**rel_data)
                framework.add_relationship(relationship)

        logger.info(f"Successfully imported data from {file_path}")
        return framework

    except Exception as e:
        logger.error(f"Error importing from JSON: {e}")
        raise


def import_from_csv(
    patterns_file: str | Path,
    relationships_file: str | Path,
    framework: P3IFFramework | None = None,
) -> P3IFFramework:
    """
    Import P3IF data from CSV files.

    Args:
        patterns_file: Path to CSV file containing patterns
        relationships_file: Path to CSV file containing relationships
        framework: Existing framework to import into (creates new one if None)

    Returns:
        P3IFFramework with imported data
    """
    if framework is None:
        framework = P3IFFramework()

    patterns_file = Path(patterns_file)
    relationships_file = Path(relationships_file)

    logger.info(f"Importing P3IF patterns from CSV: {patterns_file}")
    logger.info(f"Importing P3IF relationships from CSV: {relationships_file}")

    try:
        # Import patterns
        with open(patterns_file, encoding="utf-8-sig", newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                pattern_type = row.get("type")

                if pattern_type not in ("property", "process", "perspective"):
                    logger.warning(f"Unknown pattern type: {pattern_type}")
                    continue

                # Legacy files always use literal comma-separated text, even for JSON-like tags.
                raw_tags = row.get("tags") or ""
                if row.get("tags_json"):
                    tags = json.loads(row["tags_json"])
                    if (
                        not isinstance(tags, list)
                        or not all(isinstance(tag, str) for tag in tags)
                        or ",".join(tags) != raw_tags
                    ):
                        raise ValueError("tags_json must be a list of strings matching tags")
                else:
                    tags = raw_tags.split(",") if raw_tags else []

                # Common pattern fields
                pattern_kwargs: dict = {
                    "name": row.get("name"),
                    "description": row.get("description", ""),
                    "domain": row.get("domain", None) or None,
                    "tags": tags,
                }

                # Preserve ID if provided in CSV
                if row.get("id"):
                    pattern_kwargs["id"] = row.get("id")

                pattern: BasePattern
                if pattern_type == "property":
                    pattern = Property(**pattern_kwargs)
                elif pattern_type == "process":
                    pattern = Process(**pattern_kwargs)
                else:
                    pattern_kwargs["viewpoint"] = row.get("viewpoint", "default")
                    pattern = Perspective(**pattern_kwargs)

                framework.add_pattern(pattern)

        # Import relationships
        with open(relationships_file, encoding="utf-8-sig", newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                relationship_data = {
                    "property_id": row.get("property_id") or None,
                    "process_id": row.get("process_id") or None,
                    "perspective_id": row.get("perspective_id") or None,
                    "strength": RelationshipStrength(float(row.get("strength", 0.0))),
                    "confidence": ConfidenceScore(float(row.get("confidence", 0.0))),
                }
                if row.get("id"):
                    relationship_data["id"] = row["id"]
                framework.add_relationship(Relationship.model_validate(relationship_data))

        logger.info("Successfully imported data from CSV files")
        return framework

    except Exception as e:
        logger.error(f"Error importing from CSV: {e}")
        raise
