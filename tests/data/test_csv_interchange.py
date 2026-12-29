"""Exercise the native CSV columns through the real framework, exporter and importer."""

import csv
from pathlib import Path

import pytest
from pydantic import ValidationError

from p3if import (
    BasePattern,
    P3IFFramework,
    PatternType,
    Perspective,
    Process,
    Property,
    Relationship,
)
from p3if.data import export_to_csv, import_from_csv
from p3if.data.exporters import DataExporter

_PATTERNS = "id,type,name,description,domain,tags"
_RELATIONSHIPS = "id,property_id,process_id,perspective_id,strength,confidence\r\n"


@pytest.mark.parametrize(
    "viewpoint",
    ["", " \t ", "default", ' 視点, "é"\r\n🧭 e\u0301\rnext\nlast ', "🧭" * 100],
    ids=["empty", "whitespace", "literal-default", "quoted-unicode", "max-length"],
)
def test_csv_typed_viewpoint(tmp_path: Path, viewpoint: str) -> None:
    """Preserve the actual cell, including intentional empty text and embedded newlines."""
    framework = P3IFFramework()
    framework.add_pattern(Property(id="p", name="Metric", description="Metric", domain="test"))
    framework.add_pattern(Process(id="q", name="Action", description="Action", domain="test"))
    original = Perspective(
        id="v", name="Operator", description="Review", domain="test", viewpoint=viewpoint
    )
    framework.add_pattern(original)
    paths = DataExporter(framework).export_to_csv(tmp_path / "p.csv", tmp_path / "r.csv")

    with paths["patterns"].open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        assert rows.fieldnames == [*_PATTERNS.split(","), "viewpoint"]
        assert {row["id"]: row["viewpoint"] for row in rows} == {"p": "", "q": "", "v": viewpoint}
    restored = import_from_csv(paths["patterns"], paths["relationships"]).get_pattern("v")
    assert isinstance(restored, Perspective)
    assert restored.viewpoint == viewpoint
    assert restored.tags == []


def test_csv_generic_perspective(tmp_path: Path) -> None:
    """A base pattern on the perspective axis has no viewpoint attribute."""
    framework = P3IFFramework()
    framework.add_pattern(
        BasePattern(id="v", type=PatternType.PERSPECTIVE, name="V", description="D", domain="test")
    )
    paths = export_to_csv(framework, tmp_path / "p.csv", tmp_path / "r.csv")
    restored = import_from_csv(paths["patterns"], paths["relationships"]).get_pattern("v")
    assert isinstance(restored, Perspective)
    assert restored.viewpoint == "default"


@pytest.mark.parametrize("bom", [False, True])
def test_csv_legacy_viewpoint_and_ids(tmp_path: Path, bom: bool) -> None:
    """Read six-column input, including spreadsheet files with a UTF-8 byte order mark."""
    patterns, relationships = tmp_path / "p.csv", tmp_path / "r.csv"
    encoding = "utf-8-sig" if bom else "utf-8"
    patterns.write_bytes(
        (f"{_PATTERNS}\r\np,property,P,D,test,\r\n" 'v,perspective,V,D,test,"ops,qa"\r\n').encode(
            encoding
        )
    )
    relationships.write_bytes((_RELATIONSHIPS + "old,p,,v,0.0,1.0\r\n").encode(encoding))
    restored = import_from_csv(patterns, relationships)
    view = restored.get_pattern("v")
    assert isinstance(view, Perspective)
    assert view.viewpoint == "default"
    assert view.tags == ["ops", "qa"]
    assert restored.get_relationship("old") is not None


@pytest.mark.parametrize("cell", ["", "," + "x" * 101], ids=["truncated", "too-long"])
def test_csv_invalid_viewpoint(tmp_path: Path, cell: str) -> None:
    """A truncated row and an oversized value should still fail model validation."""
    patterns, relationships = tmp_path / "p.csv", tmp_path / "r.csv"
    patterns.write_bytes(f"{_PATTERNS},viewpoint\r\nv,perspective,V,D,test,{cell}\r\n".encode())
    relationships.write_bytes(_RELATIONSHIPS.encode())
    with pytest.raises(ValidationError, match="viewpoint"):
        import_from_csv(patterns, relationships)


def test_csv_relationship_identity_and_absent_endpoints(tmp_path: Path) -> None:
    """Preserve IDs, zero scores and each choice of absent axis alongside a triple."""
    framework = P3IFFramework()
    framework.add_pattern(Property(id="p", name="Metric", description="M", domain="x"))
    framework.add_pattern(Process(id="q", name="Action", description="A", domain="x"))
    framework.add_pattern(
        Perspective(id="v", name="View", description="D", domain="x", viewpoint="")
    )
    for key, prop, proc, view in [
        ("p-q", "p", "q", None),
        ("p-v", "p", None, "v"),
        ("q-v", None, "q", "v"),
        ('三, "軸"', "p", "q", "v"),
    ]:
        framework.add_relationship(
            Relationship(
                id=key,
                property_id=prop,
                process_id=proc,
                perspective_id=view,
                strength=0.0,
                confidence=0.125,
            )
        )
    paths = export_to_csv(framework, tmp_path / "p.csv", tmp_path / "r.csv")
    restored = import_from_csv(paths["patterns"], paths["relationships"])
    assert len(restored.get_all_relationships()) == 4
    fields = {"id", "property_id", "process_id", "perspective_id", "strength", "confidence"}
    for original in framework.get_all_relationships():
        result = restored.get_relationship(original.id)
        assert result is not None
        assert result.model_dump(include=fields) == original.model_dump(include=fields)


@pytest.mark.parametrize("with_column", [False, True])
def test_csv_generate_missing_relationship_id(tmp_path: Path, with_column: bool) -> None:
    """Keep generating IDs when the legacy column or its value is missing."""
    patterns, relationships = tmp_path / "p.csv", tmp_path / "r.csv"
    patterns.write_bytes(f"{_PATTERNS}\r\np,property,P,D,x,\r\nq,process,Q,D,x,\r\n".encode())
    header = _RELATIONSHIPS if with_column else _RELATIONSHIPS.removeprefix("id,")
    row = ("," if with_column else "") + "p,q,,1,0\r\n"
    relationships.write_bytes((header + row).encode())
    (result,) = import_from_csv(patterns, relationships).get_all_relationships()
    assert result.id
    assert result.strength == 1.0
    assert result.confidence == 0.0


@pytest.mark.parametrize("endpoints", [",,", "p,,"])
def test_csv_empty_cells_do_not_count_as_connections(tmp_path: Path, endpoints: str) -> None:
    """CSV empty cells must not bypass the two-endpoint rule."""
    patterns, relationships = tmp_path / "p.csv", tmp_path / "r.csv"
    patterns.write_bytes(f"{_PATTERNS}\r\np,property,P,D,x,\r\n".encode())
    relationships.write_bytes(f"{_RELATIONSHIPS}r,{endpoints},1,0\r\n".encode())
    with pytest.raises(ValidationError, match="at least two dimensions"):
        import_from_csv(patterns, relationships)
