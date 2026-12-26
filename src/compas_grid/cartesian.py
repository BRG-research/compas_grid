"""Grids based on an orthonormal coordinate frame."""

from collections.abc import Mapping
from typing import Union

from compas.geometry import Frame
from compas.geometry import Point

from .grid import Grid


class CartesianGrid(Grid):
    """A grid of independently spaced marks along three orthogonal axes.

    Parameters
    ----------
    u, v, w
        Labelled distances along the X, Y, and Z axes of the grid frame.
    frame
        Origin and orientation of the grid. Defaults to world XY.
    name
        Optional name of the grid.

    """

    @property
    def __data__(self) -> dict[str, object]:
        return {**super().__data__, "frame": self.frame}

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Mapping[str, float],
        *,
        frame: Union[Frame, None] = None,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(u, v, w, name=name)
        self._frame = Frame.worldXY() if frame is None else frame.copy()

    @property
    def frame(self) -> Frame:
        """Copy of the grid origin and orientation."""
        return self._frame.copy()

    def _point_at(self, u: float, v: float, w: float) -> Point:
        return self._frame.to_world_coordinates((u, v, w))

    def _frame_at(self, u: float, v: float, w: float) -> Frame:
        return Frame(self._point_at(u, v, w), self._frame.xaxis, self._frame.yaxis)
