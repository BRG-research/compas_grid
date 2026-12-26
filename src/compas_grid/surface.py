"""Grids based on the parameters and normals of a COMPAS surface."""

from collections.abc import Mapping
from typing import Union

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Surface
from compas.itertools import pairwise

from .grid import Grid
from .grid import GridAxis


class SurfaceGrid(Grid):
    """Lay out nodes on a parametric surface and at signed normal offsets.

    Parameters
    ----------
    u, v
        Labelled parameters in the surface's U and V domains.
    w
        Labelled signed distances along the surface normal. Omit W for a
        two-coordinate grid on the surface itself.
    surface
        A COMPAS surface that evaluates points and frames. Its frame defines
        the local orientation and normal. The grid works on a copy.
    name
        Optional name of the grid.

    Notes
    -----
    Parameter intervals are evaluated as given. Span placements follow straight
    chords, and face origins are evaluated at the mean of the side parameters.
    Offset nodes can coincide or cross on a curved surface. Placements require
    distinct endpoints and a nondegenerate orientation.

    """

    @property
    def __data__(self) -> dict[str, object]:
        return {**super().__data__, "surface": self.surface}

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Union[Mapping[str, float], None] = None,
        *,
        surface: Surface,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(u, v, w, name=name)
        domains: tuple[tuple[GridAxis, tuple[float, float]], ...] = (("u", surface.domain_u), ("v", surface.domain_v))
        for axis, (lower, upper) in domains:
            if any(not lower <= parameter <= upper for parameter in self.marks(axis).values()):
                raise ValueError(f"Grid marks on axis {axis!r} must lie in the surface domain [{lower}, {upper}].")
        self._surface = surface.copy()

    @property
    def surface(self) -> Surface:
        """Copy of the grid's reference surface."""
        return self._surface.copy()

    def _line_parameters(self, axis: GridAxis, resolution: int) -> list[float]:
        """Subdivide surface parameters and keep normal-offset lines straight."""
        marks = super()._line_parameters(axis, resolution)
        if axis == "w":
            return marks
        parameters = [a + (b - a) * (i / resolution) for a, b in pairwise(marks) for i in range(resolution)]
        parameters.append(marks[-1])
        return parameters

    def _point_at(self, u: float, v: float, w: float) -> Point:
        if w == 0:
            return self._surface.point_at(u, v)
        return self._frame_at(u, v, w).point

    def _frame_at(self, u: float, v: float, w: float) -> Frame:
        frame = self._surface.frame_at(u, v)
        return Frame(frame.point + frame.zaxis * w, frame.xaxis, frame.yaxis)
