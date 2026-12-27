import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas_grid import UVGrid
from compas_grid import UVWGrid


def test_query_grid_entities_by_metadata_and_fixed_marks() -> None:
    grid = UVWGrid.from_spacing(("A", "B", "C", "D"), ("Front", "Back"), ("L1", "L2"))
    front = {"v": "Front", "w": "L1"}
    first, opening, last = grid.edges("u", fixed=front)
    grid.set_metadata_for(grid.edges("u", fixed=front), {"role": "facade", "bearing": True})
    grid.set_metadata(opening[::-1], {"role": "opening", "bearing": 1})
    grid.set_metadata(first[0], {"role": "support", "reference": None})

    face = next(grid.faces(("u", "v"), fixed={"w": "L1"}))
    grid.set_metadata(face[::-1], {"role": "floor"})

    assert tuple(grid.edges("u", fixed=front, where={"role": "facade", "bearing": True})) == (first, last)
    assert tuple(grid.edges(where={"bearing": 1})) == (opening,)
    assert tuple(grid.edges("u", fixed={"v": "Back"}, where={"role": "facade"})) == ()
    assert tuple(grid.nodes(fixed={"w": "L1"}, where={"reference": None})) == (first[0],)
    assert tuple(grid.faces(where={"role": "floor"})) == (face,)
    assert next(grid.faces(("v", "u"), where={"role": "floor"}))[1] == face[-1]
    assert grid.metadata(opening) == {"role": "opening", "bearing": 1}

    grid.set_metadata_for(grid.edges(where={"role": "facade"}), {})
    assert tuple(grid.edges(where={"role": "facade"})) == ()
    assert grid.metadata(last) == {}
    assert grid.metadata(face) == {"role": "floor"}


def test_metadata_round_trip_move_and_translation_keep_independent_values() -> None:
    grid = UVGrid.from_spacing(("Z", "B", "A"), ("1", "2"), u_spacing=2)
    edge = next(grid.edges("u"))
    tags = ["perimeter"]
    grid.set_metadata(edge, {"tags": tags, "settings": {"visible": True}})
    tags.clear()

    restored = json_loads(json_dumps(grid))
    moved = restored.with_moved_mark("u", "B", 3)
    translated = moved.translated((0, 0, 5))
    copied = moved.copy()

    expected = {"tags": ["perimeter"], "settings": {"visible": True}}
    for version in (grid, restored, moved, translated, copied):
        assert version.metadata(edge[::-1]) == expected
    result = moved.metadata(edge)
    result["tags"].clear()
    assert moved.metadata(edge) == expected
    assert grid.guid == restored.guid == moved.guid
    assert translated.guid != moved.guid
    assert copied.guid != moved.guid
    assert moved.node_point(edge[1]).x == pytest.approx(3)

    moved.set_metadata(edge, {"role": "opening"})
    assert restored.metadata(edge) == expected
    assert translated.metadata(edge) == expected
    with pytest.raises(ValueError, match="cannot cross"):
        restored.with_moved_mark("u", "B", 5)


def test_metadata_validates_topology_and_json_values_before_updating() -> None:
    grid = UVGrid.from_spacing(("A", "B", "C"), ("1", "2"))
    edge = next(grid.edges("u"))
    grid.set_metadata(edge, {"role": "facade"})

    with pytest.raises(ValueError, match="adjacent edge"):
        grid.set_metadata_for((edge, (("A", "1"), ("C", "1"))), {"role": "opening"})
    with pytest.raises(ValueError, match="elementary face"):
        grid.set_metadata((("A", "1"), ("B", "1"), ("B", "2"), ("C", "2")), {"role": "floor"})
    with pytest.raises(KeyError, match="unknown"):
        grid.metadata(("unknown", "1"))
    with pytest.raises(ValueError, match="finite"):
        grid.set_metadata(edge, {"offset": float("inf")})
    with pytest.raises(ValueError, match="reserved"):
        grid.set_metadata(edge, {"options": {"dtype": "example"}})
    assert grid.metadata(edge) == {"role": "facade"}
