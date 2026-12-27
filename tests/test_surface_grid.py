from math import sqrt

import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import CylindricalSurface
from compas.geometry import NurbsSurface
from compas_grid import SurfaceGrid


def test_surface_span_can_follow_a_chord_parallel_to_the_start_normal() -> None:
    surface = CylindricalSurface(radius=2)
    grid = SurfaceGrid({"start": 0, "opposite": 0.5, "seam": 1}, {"bottom": 0}, {"surface": 0}, surface=surface)
    start = ("start", "bottom", "surface")
    opposite = ("opposite", "bottom", "surface")
    span = grid.resolve(grid.span(start, opposite))

    assert tuple(span.point) == pytest.approx((2, 0, 0))
    assert tuple(span.xaxis) == pytest.approx((-1, 0, 0))
    assert tuple(span.yaxis) == pytest.approx((0, 0, 1))
    with pytest.raises(ValueError, match="coincident endpoints"):
        grid.resolve(grid.span(start, ("seam", "bottom", "surface")))


def test_nurbs_grid_offsets_face_center_and_placement_of_brep() -> None:
    pytest.importorskip("compas_occt")
    # The bilinear patch is S(u, v) = (4u, 3v, 2uv).
    surface = NurbsSurface.from_points([[[0, 0, 0], [4, 0, 0]], [[0, 3, 0], [4, 3, 2]]], degree_u=1, degree_v=1)
    grid = SurfaceGrid({"near": 0, "far": 1}, {"left": 0, "right": 1}, {"surface": 0, "offset": 2}, surface=surface)
    start = ("near", "left", "surface")
    offset = ("far", "right", "offset")
    x_end = ("far", "left", "surface")
    y_end = ("near", "right", "surface")
    node = grid.node(*offset)

    face = grid.resolve(grid.face(start, x_end, y_end))
    assert tuple(face.point) == pytest.approx((2, 1.5, 0.5))
    assert tuple(face.xaxis) == pytest.approx((1, 0, 0))

    # The normal at (1, 1) is the normalized cross product of (4, 0, 2) and (0, 3, 2).
    normal = (-6, -8, 12)
    scale = 2 / sqrt(sum(component**2 for component in normal))
    expected = tuple(value + scale * component for value, component in zip((4, 3, 2), normal))
    assert tuple(grid.resolve(node).point) == pytest.approx(expected)

    solid = Brep.from_box(Box(0.5)).transformed(grid.transformation(node))
    assert solid.volume == pytest.approx(0.125)

    recovered, recovered_node = json_loads(json_dumps([grid, node]))
    assert tuple(recovered.resolve(recovered_node).point) == pytest.approx(expected)
    with pytest.raises(ValueError, match="surface domain"):
        grid.with_moved_mark("u", "far", 2)
