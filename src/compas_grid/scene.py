"""Backend-neutral scene settings for spatial grids."""

from typing import Union
from uuid import UUID

from compas.colors import Color
from compas.geometry import Transformation
from compas.scene import SceneObject
from compas.scene import SceneStateField

from .grid import Grid


class GridObject(SceneObject):
    """Display one occurrence of a structured grid.

    Parameters
    ----------
    item
        The grid represented by the occurrence.
    show_nodes, show_lines
        Whether to show grid nodes and grid lines independently.
    nodesize, linewidth
        Node diameter and line width in logical pixels.
    resolution
        Number of intervals sampled between marks on curved grid lines.
    item_guid
        The GUID used to bind an unresolved grid when loading a scene.
    name, color, opacity, show, transformation, extensions
        Shared scene-object settings.

    """

    __scene_state_namespace__ = "compas_grid.scene.GridObject"
    __scene_state_fields__ = (
        SceneStateField("show_nodes", bool, default=True, required=False, editable=True),
        SceneStateField("show_lines", bool, default=True, required=False, editable=True),
        SceneStateField("nodesize", (int, float), default=6.0, required=False, editable=True),
        SceneStateField("linewidth", (int, float), default=1.5, required=False, editable=True),
        SceneStateField("resolution", int, default=16, required=False),
    )

    def __init__(
        self,
        item: Union[Grid, None] = None,
        *,
        show_nodes: bool = True,
        show_lines: bool = True,
        nodesize: float = 6.0,
        linewidth: float = 1.5,
        resolution: int = 16,
        item_guid: Union[UUID, None] = None,
        name: Union[str, None] = None,
        color: Union[Color, None] = None,
        opacity: float = 1.0,
        show: bool = True,
        transformation: Union[Transformation, None] = None,
        extensions: Union[dict[str, dict[str, object]], None] = None,
    ) -> None:
        super().__init__(item=item, item_guid=item_guid, name=name, color=color, opacity=opacity, show=show, transformation=transformation, extensions=extensions)
        self.show_nodes = show_nodes
        self.show_lines = show_lines
        self.nodesize = nodesize
        self.linewidth = linewidth
        self.resolution = resolution

    @property
    def grid(self) -> Grid:
        """Return the grid bound to this occurrence."""
        item = self.item
        if not isinstance(item, Grid):
            raise TypeError("A GridObject requires a grid item.")
        return item


__all__ = ["GridObject"]
