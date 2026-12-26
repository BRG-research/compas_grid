import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Frame
from compas.geometry import Line
from compas_grid import CartesianGrid


def test_cartesian_placements_in_a_rotated_nonuniform_grid() -> None:
    frame = Frame([10, 20, 30], [0, 1, 0], [0, 0, 1])
    grid = CartesianGrid({"B": 7, "A": 0}, {"near": -1, "far": 2}, {"low": 0, "high": 3}, frame=frame)
    start = ("A", "near", "low")
    x_end = ("B", "near", "low")
    z_end = ("A", "near", "high")
    frame.point.x = -100

    assert next(grid.nodes()) == start
    assert tuple(grid.point_at(start)) == pytest.approx((10, 20, 29))
    assert tuple(grid.resolve(grid.node(*start)).xaxis) == pytest.approx((0, 1, 0))

    span = grid.resolve(grid.span(x_end, start))
    assert tuple(span.xaxis) == pytest.approx((0, -1, 0))
    assert tuple(span.zaxis) == pytest.approx((1, 0, 0))
    assert tuple(grid.resolve(grid.span(start, z_end)).yaxis) == pytest.approx((0, 1, 0))

    face = grid.resolve(grid.face(start, x_end, z_end))
    assert tuple(face.point) == pytest.approx((11.5, 23.5, 29))
    assert tuple(face.zaxis) == pytest.approx((0, 0, -1))

    geometry = Line([0, 0, 0], [2, 0, 0]).transformed(grid.transformation(grid.span(start, x_end)))
    assert tuple(geometry.start) == pytest.approx((10, 20, 29))
    assert tuple(geometry.end) == pytest.approx((10, 22, 29))


def test_round_trip_and_mark_moves_preserve_placement_references() -> None:
    grid = CartesianGrid({"A": 0, "B": 2, "C": 5}, {"1": 0}, {"base": 0}, name="Test grid")
    reference = grid.node("B", "1", "base")
    restored, restored_reference = json_loads(json_dumps([grid, reference]))
    updated = restored.with_moved_mark("u", "B", 3)

    assert type(updated) is CartesianGrid
    assert restored.guid == updated.guid == grid.guid
    assert updated.name == grid.name
    assert restored_reference.nodes == reference.nodes
    assert tuple(updated.resolve(restored_reference).point) == pytest.approx((3, 0, 0))
    assert tuple(restored.resolve(restored_reference).point) == pytest.approx((2, 0, 0))
    with pytest.raises(ValueError, match="cannot cross"):
        restored.with_moved_mark("u", "B", 6)
    with pytest.raises(ValueError, match="different grid"):
        grid.copy().resolve(reference)


def test_grid_rejects_invalid_marks_and_unresolvable_placements() -> None:
    with pytest.raises(ValueError, match="distinct"):
        CartesianGrid({"A": 0, "B": 0}, {"1": 0}, {"base": 0})
    with pytest.raises(ValueError, match="finite"):
        CartesianGrid({"A": float("inf")}, {"1": 0}, {"base": 0})

    grid = CartesianGrid({"A": 0, "B": 2}, {"1": 0, "2": 1}, {"base": 0})
    a, b = ("A", "1", "base"), ("B", "1", "base")
    with pytest.raises(KeyError, match="missing"):
        grid.resolve(grid.node("missing", "1", "base"))
    with pytest.raises(ValueError, match="exactly one"):
        grid.resolve(grid.span(a, ("B", "2", "base")))
    with pytest.raises(ValueError, match="different axes"):
        grid.resolve(grid.face(a, b, b))
