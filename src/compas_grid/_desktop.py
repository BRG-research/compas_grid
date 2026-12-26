"""Draw grid occurrences in the optional COMPAS Desktop backend."""

from importlib import import_module
from typing import Union

import numpy as np

from compas.colors import Color
from compas.itertools import pairwise
from compas.scene import Scene
from compas.scene import register_scene_operation

from .scene import GridObject

# Desktop is optional. This module is loaded only by its Scene operations hook.
_desktop_plugins = import_module("compas_desktop.plugins")
_drawing = import_module("compas_desktop.rendering")


def register_desktop_operations() -> None:
    """Register drawing and cleanup through the Core operation registry."""
    register_scene_operation(_desktop_plugins.DESKTOP_CONTEXT, GridObject, "draw", _draw)
    register_scene_operation(_desktop_plugins.DESKTOP_CONTEXT, GridObject, "clear", _clear)


def _draw(scene: Union[Scene, None], target: GridObject, runtime: object) -> list[object]:
    """Return the enabled line and point batches in scene world coordinates."""
    grid = target.grid
    color = (target.color or Color.white()).rgb
    transformation = target.worldtransformation
    components: list[object] = []
    if target.show_lines and target.linewidth > 0:
        points = [point for polyline in grid.polylines(target.resolution) for segment in pairwise(polyline.points) for point in segment]
        if points:
            rows = np.asarray([(*point.transformed(transformation), *color) for point in points], dtype=np.float32)
            components.append(_drawing.ComponentDrawing(target.guid, _drawing.Primitive.LINES, rows, target.linewidth))
    if target.show_nodes and target.nodesize > 0:
        rows = np.asarray([(*grid.node_point(node).transformed(transformation), *color) for node in grid.nodes()], dtype=np.float32)
        components.append(_drawing.ComponentDrawing(target.guid, _drawing.Primitive.POINTS, rows, target.nodesize, round_points=True))
    return [_drawing.ObjectDrawing(np.empty((0, 6), dtype=np.float32), tuple(components))] if components else []


def _clear(scene: Scene, target: GridObject, runtime: object, resources: tuple[object, ...]) -> None:
    """Leave cleanup to Desktop, which owns the returned drawing batches."""
