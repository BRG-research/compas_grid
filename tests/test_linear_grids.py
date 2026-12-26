from math import sqrt

import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import CylindricalSurface
from compas.geometry import Line
from compas_grid import SurfaceGrid
from compas_grid import UVGrid
from compas_grid import UVWGrid
from compas_grid import marks_from_spacing


def test_uv_grid_keeps_skew_grid_geometry_and_provides_a_rigid_frame() -> None:
    grid = UVGrid.from_spacing(("A", "B", "C"), ("one", "two"), u_spacing=(4, 6), v_spacing=5, origin=(10, 0, 3), v_direction=(3, 4, 0))
    start = ("A", "one")
    assert grid.axes == ("u", "v")
    assert grid.coordinates(("C", "two")) == (10, 5)
    assert tuple(grid.node_point(("B", "two"))) == pytest.approx((17, 4, 3))
    assert tuple(grid.point_at((2.0, 2.5))) == pytest.approx((13.5, 2, 3))
    assert tuple(grid.frame_at((2.0, 2.5)).yaxis) == pytest.approx((0, 1, 0))

    span = grid.span(start, ("C", "one"), at=0.5, up=(0, 0, 1))
    placed = Line([-2, 0, 0], [2, 0, 0]).transformed(grid.transformation(span))
    assert tuple(placed.start) == pytest.approx((13, 0, 3))
    assert tuple(placed.end) == pytest.approx((17, 0, 3))
    assert tuple(grid.resolve(grid.node(*start)).point) == pytest.approx((10, 0, 3))

    corner, x_end, _, y_end = next(grid.faces())
    at_corner = grid.resolve(grid.face(corner, x_end, y_end, at=(0, 0)))
    at_center = grid.resolve(grid.face(corner, x_end, y_end))
    assert tuple(at_corner.point) == pytest.approx((10, 0, 3))
    assert tuple(at_center.point) == pytest.approx((13.5, 2, 3))
    assert tuple(at_center.yaxis) == pytest.approx((0, 1, 0))

    with pytest.raises(ValueError, match="independent of its chord"):
        grid.resolve(grid.span(start, ("C", "one"), up=(1, 0, 0)))


def test_uvw_topology_filters_by_marks_and_uses_consecutive_intervals() -> None:
    grid = UVWGrid.from_spacing(3, ("A", "B"), ("base", "upper"), w_spacing=5, w_direction=(1, 0, 1))
    center = ("2", "A", "upper")
    assert list(grid.nodes(fixed={"u": "2", "w": "upper"})) == [center, ("2", "B", "upper")]
    assert list(grid.edges("u", fixed={"v": "A", "w": "upper"})) == [(("1", "A", "upper"), center), (center, ("3", "A", "upper"))]
    assert list(grid.neighbors(center)) == [("1", "A", "upper"), ("3", "A", "upper"), ("2", "B", "upper"), ("2", "A", "base")]
    assert list(grid.faces(("v", "u"), fixed={"w": "upper"}))[1] == (center, ("2", "B", "upper"), ("3", "B", "upper"), ("3", "A", "upper"))
    assert len(list(grid.faces())) == 11
    assert tuple(grid.node_point(center)) == pytest.approx((1 + 5 / sqrt(2), 0, 5 / sqrt(2)))
    with pytest.raises(ValueError, match="independent of the U/V plane"):
        UVWGrid.from_spacing(2, 2, 2, w_direction=(1, 1, 0))


def test_spacing_and_translation_make_independent_storey_layouts() -> None:
    assert marks_from_spacing(range(1, 4), (5, 7), start=-2) == {"1": -2, "2": 3, "3": 10}
    assert marks_from_spacing(1, ()) == {"1": 0}
    with pytest.raises(ValueError, match="Expected 2 bay widths"):
        marks_from_spacing(("A", "B", "C"), (5,))
    with pytest.raises(ValueError, match="unique"):
        marks_from_spacing((1, "1"), 2)
    with pytest.raises(ValueError, match="finite and positive"):
        marks_from_spacing(2, (0,))

    lower = UVGrid.from_spacing(2, ("A", "B", "C"), v_spacing=(4, 6), v_direction=(0, -1, 0), up=(0, 0, 1))
    upper = lower.translated((0, 0, 3.2), name="Upper")
    assert upper.guid != lower.guid
    assert upper.name == "Upper"
    assert tuple(upper.node_point(("2", "C"))) == pytest.approx((1, -10, 3.2))
    assert tuple(lower.node_frame(("2", "C")).zaxis) == pytest.approx((0, 0, 1))

    ref = upper.span(("2", "A"), ("2", "C"), at=0.5, up=(0, 0, 1))
    restored, placement = json_loads(json_dumps([upper, ref]))
    updated = restored.with_moved_mark("v", "C", 12)
    assert type(updated) is UVGrid
    assert updated.guid == upper.guid
    assert tuple(updated.resolve(placement).point) == pytest.approx((1, -6, 3.2))
    assert tuple(updated.resolve(placement).zaxis) == pytest.approx((0, 0, 1))


def test_surface_grid_separates_parameter_evaluation_from_chord_placement() -> None:
    grid = SurfaceGrid({"A": 0, "B": 0.5}, {"lower": 0, "upper": 1}, surface=CylindricalSurface(radius=2))
    start, end = ("A", "lower"), ("B", "lower")
    assert grid.axes == ("u", "v")
    assert tuple(grid.point_at((0.25, 0))) == pytest.approx((0, 2, 0))
    assert tuple(grid.resolve(grid.span(start, end, at=0.5)).point) == pytest.approx((0, 0, 0))
    assert tuple(grid.resolve(grid.face(start, end, ("A", "upper"))).point) == pytest.approx((0, 2, 0.5))
    line = grid.gridline("u", fixed={"v": "lower"}, resolution=4)
    assert tuple(line.points[2]) == pytest.approx((0, 2, 0))
    assert len(list(grid.polylines(axis="u", fixed={"v": "lower"}))) == 1
    assert [len(polyline.points) for polyline in grid.polylines(resolution=4)] == [5, 5, 5, 5]
    assert json_loads(json_dumps(grid)).axes == ("u", "v")
    with pytest.raises(ValueError, match="requires 2 coordinates"):
        grid.point_at((0, 0, 0))
