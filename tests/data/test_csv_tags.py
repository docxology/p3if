"""Check unambiguous tag boundaries while keeping legacy CSV text readable."""

import csv
import json
from pathlib import Path

import pytest

from p3if import P3IFFramework, Perspective, Process, Property
from p3if.data import export_to_csv, import_from_csv


def test_csv_ambiguous_and_simple_tags(tmp_path: Path) -> None:
    """An extra column records boundaries only on rows with comma-containing tags."""
    source = P3IFFramework()
    patterns = [
        Property(id="p", name="P", description="D", domain="x", tags=["ops,qa"]),
        Process(id="q", name="Q", description="D", domain="x", tags=["ops,"]),
        Perspective(
            id="v",
            name="V",
            description="D",
            domain="x",
            viewpoint="",
            tags=[",", 'ä,"quoted"\r\n同行', ",edge", "ops,qa", "ops,qa"],
        ),
        Property(id="s", name="Simple", description="D", domain="x", tags=["ops", "qa"]),
        Property(id="e", name="Empty", description="D", domain="x"),
    ]
    for pattern in patterns:
        source.add_pattern(pattern)
    paths = export_to_csv(source, tmp_path / "p.csv", tmp_path / "r.csv")
    with paths["patterns"].open(encoding="utf-8", newline="") as stream:
        rows = {row["id"]: row for row in csv.DictReader(stream)}
    restored = import_from_csv(paths["patterns"], paths["relationships"])
    for pattern in patterns:
        row = rows[pattern.id]
        assert row["tags"] == ",".join(pattern.tags)
        saved = restored.get_pattern(pattern.id)
        assert saved is not None and saved.tags == pattern.tags
        if any("," in tag for tag in pattern.tags):
            assert json.loads(row["tags_json"]) == pattern.tags
        else:
            assert row["tags_json"] == ""


def test_csv_legacy_tags_are_literal(tmp_path: Path) -> None:
    """Avoid guessing structured data from a legacy tag that looks like JSON."""
    source = P3IFFramework()
    tags = ['["ops"]', "[]", 'a"b', "x\\y", "normal"]
    source.add_pattern(Property(id="p", name="P", description="D", domain="x", tags=tags))
    paths = export_to_csv(source, tmp_path / "p.csv", tmp_path / "r.csv")
    assert "tags_json" not in paths["patterns"].read_bytes().splitlines()[0].decode()
    restored = import_from_csv(paths["patterns"], paths["relationships"]).get_pattern("p")
    assert restored is not None and restored.tags == tags


@pytest.mark.parametrize("structured", ["broken", "null", "[1]", '["other"]'])
def test_csv_reject_invalid_or_conflicting_tags(tmp_path: Path, structured: str) -> None:
    """Refuse malformed arrays and inconsistent edits to the two representations."""
    patterns, relationships = tmp_path / "p.csv", tmp_path / "r.csv"
    with patterns.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "type", "name", "description", "domain", "tags", "tags_json"])
        writer.writerow(["p", "property", "P", "D", "x", "ops,qa", structured])
    relationships.write_bytes(b"id,property_id,process_id,perspective_id,strength,confidence\r\n")
    with pytest.raises(ValueError):
        import_from_csv(patterns, relationships)
