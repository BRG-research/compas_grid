import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import CylindricalSurface
from compas.geometry import Translation
from compas.scene import Scene
from compas_grid import CartesianGrid
from compas_grid import SurfaceGrid
from compas_grid import UVGrid
from compas_grid.scene import GridObject


def test_scene_discovers_grid_objects_and_persists_settings() -> None:
    grid = CartesianGrid({"A": 0, "B": 3}, {"1": 0}, {"base": 0})
    scene = Scene()
    occurrence = scene.add(grid, show_nodes=False, linewidth=2.5, resolution=8)
    assert isinstance(occurrence, GridObject)
    assert occurrence.grid is grid

    restored_scene, restored_grid = json_loads(json_dumps([scene, grid]))
    restored_scene.bind(restored_grid)
    restored = restored_scene.object(occurrence.guid)
    assert isinstance(restored, GridObject)
    assert restored.grid.guid == grid.guid
    assert restored.show_nodes is False
    assert restored.show_lines is True
    assert restored.linewidth == 2.5
    assert restored.resolution == 8


def test_surface_lines_follow_the_grid_instead_of_span_chords() -> None:
    grid = SurfaceGrid({"A": 0, "B": 0.5}, {"1": 0}, {"base": 0, "outer": 1}, surface=CylindricalSurface(radius=2))
    inner, outer, start_offset, end_offset = grid.polylines(resolution=4)

    assert len(inner.points) == len(outer.points) == 5
    assert tuple(inner.points[2]) == pytest.approx((0, 2, 0))
    assert tuple(outer.points[2]) == pytest.approx((0, 3, 0))
    assert len(start_offset.points) == len(end_offset.points) == 2
    assert tuple(start_offset.points[-1]) == pytest.approx((3, 0, 0))


def test_desktop_drawing_uses_grid_owner_visibility_and_world_coordinates() -> None:
    pytest.importorskip("compas_desktop")
    from compas_desktop.plugins import DESKTOP_CONTEXT
    from compas_desktop.rendering import Primitive

    grid = UVGrid.from_spacing(("A", "B"), ("1",), u_spacing=3)
    scene = Scene(context=DESKTOP_CONTEXT)
    parent = scene.add_group("Parent", transformation=Translation.from_vector([0, 5, 0]))
    occurrence = scene.add(grid, parent=parent, transformation=Translation.from_vector([0, 0, 2]), linewidth=3.0)

    (drawing,) = scene.draw_object(occurrence)
    lines, points = drawing.components
    assert lines.primitive is Primitive.LINES
    assert points.primitive is Primitive.POINTS
    assert lines.guid == points.guid == occurrence.guid
    assert lines.size == 3.0
    assert lines.rows[:, :3].tolist() == [[0, 5, 2], [3, 5, 2]]
    assert points.rows[:, :3].tolist() == [[0, 5, 2], [3, 5, 2]]

    occurrence.update_editable_attribute("show_nodes", False)
    (drawing,) = scene.draw_object(occurrence)
    assert [batch.primitive for batch in drawing.components] == [Primitive.LINES]
    scene.clear_object(occurrence)
