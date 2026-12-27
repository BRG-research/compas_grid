"""Linear grids with independently oriented parameter directions."""

from collections.abc import Mapping
from collections.abc import Sequence
from math import isfinite
from typing import Union

from typing_extensions import Self
from typing_extensions import TypeAlias

from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Vector
from compas.tolerance import TOL

from .grid import Grid
from .grid import GridAxis
from .grid import VectorInput

_Labels: TypeAlias = Union[int, Sequence[Union[str, int]]]
_Spacing: TypeAlias = Union[float, Sequence[float]]
_PointInput: TypeAlias = Union[Point, Sequence[float]]


def marks_from_spacing(labels: _Labels, spacing: _Spacing, *, start: float = 0.0) -> dict[str, float]:
    """Build labelled coordinates from one spacing or a sequence of bay widths.

    Parameters
    ----------
    labels
        Ordered labels, or a positive mark count for labels `"1"`, `"2"`, and
        so on. Integer labels in a sequence are converted to strings.
    spacing
        A positive uniform spacing or one positive width per interval.
    start
        Coordinate of the first mark.

    Returns
    -------
    dict[str, float]
        Labelled coordinates in increasing order.

    """
    if isinstance(labels, bool) or isinstance(labels, str):
        raise ValueError("Use a positive mark count or a sequence of labels.")
    names = [str(i + 1) for i in range(labels)] if isinstance(labels, int) else [str(label) for label in labels]
    if not names or any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError("Mark labels must be nonempty and unique.")
    if isinstance(start, bool) or not isfinite(start):
        raise ValueError("The first mark must have a finite coordinate.")

    count = len(names) - 1
    if isinstance(spacing, (int, float)):
        if isinstance(spacing, bool) or not isfinite(spacing) or spacing <= 0:
            raise ValueError("A spacing must be finite and positive.")
        widths = [float(spacing)] * count
    else:
        widths = list(spacing)
        if len(widths) != count:
            raise ValueError(f"Expected {count} bay widths for {len(names)} marks.")
        if any(isinstance(width, bool) or not isfinite(width) or width <= 0 for width in widths):
            raise ValueError("Bay widths must be finite and positive.")

    coordinate = float(start)
    marks = {names[0]: coordinate}
    for name, width in zip(names[1:], widths):
        next_coordinate = coordinate + width
        if not isfinite(next_coordinate) or next_coordinate <= coordinate:
            raise ValueError("Bay widths must produce distinct finite coordinates.")
        marks[name] = coordinate = next_coordinate
    return marks


def _unit_direction(direction: VectorInput) -> Vector:
    x, y, z = direction
    vector = Vector(x, y, z)
    if not all(isfinite(value) for value in vector) or not isfinite(vector.length) or TOL.is_zero(vector.length):
        raise ValueError("Grid directions must be finite and nonzero.")
    return vector.unitized()


class _LinearGrid(Grid):
    """Shared coordinate mapping and rigid frames for linear grids."""

    @property
    def __data__(self) -> dict[str, object]:
        return {
            **super().__data__,
            "origin": self.origin,
            **{f"{axis}_direction": self.direction(axis) for axis in self.axes},
            "up": self._up.copy() if self._up is not None else None,
        }

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Union[Mapping[str, float], None],
        *,
        origin: _PointInput,
        u_direction: VectorInput,
        v_direction: VectorInput,
        w_direction: VectorInput = (0, 0, 1),
        up: Union[VectorInput, None],
        name: Union[str, None],
    ) -> None:
        super().__init__(u, v, w, name=name)
        x, y, z = origin
        self._origin = Point(x, y, z)
        if not all(isfinite(value) for value in self._origin):
            raise ValueError("The grid origin must be finite.")

        self._u_direction = _unit_direction(u_direction)
        self._v_direction = _unit_direction(v_direction)
        normal = self._u_direction.cross(self._v_direction)
        if TOL.is_zero(normal.length):
            raise ValueError("Grid directions U and V must be independent.")
        normal.unitize()

        self._w_direction = _unit_direction(w_direction) if w is not None else normal
        if w is not None and TOL.is_zero(normal.dot(self._w_direction)):
            raise ValueError("Grid direction W must be independent of the U/V plane.")

        self._up = _unit_direction(up) if up is not None else None
        if self._up is not None:
            side = normal.dot(self._up)
            if TOL.is_zero(side):
                raise ValueError("The grid up direction must point out of the U/V plane.")
            if side < 0:
                normal = -normal
        self._frame_y = normal.cross(self._u_direction)

    @property
    def origin(self) -> Point:
        """Copy of the point corresponding to zero on all grid axes."""
        return self._origin.copy()

    def direction(self, axis: GridAxis) -> Vector:
        """Return the unit vector in the increasing parameter direction."""
        return (self._u_direction, self._v_direction, self._w_direction)[self.axes.index(axis)].copy()

    def translated(self, vector: VectorInput, *, name: Union[str, None] = None) -> Self:
        """Return the same layout at a new origin with its own grid identity."""
        data = self.__data__
        x, y, z = vector
        data["origin"] = self._origin + Vector(x, y, z)
        return type(self).__jsonload__(data, name=self.name if name is None else name)

    def _point_at(self, u: float, v: float, w: float) -> Point:
        return self._origin + self._u_direction * u + self._v_direction * v + self._w_direction * w

    def _frame_at(self, u: float, v: float, w: float) -> Frame:
        # The placement frame is orthonormal even when the geometric axes are skew.
        return Frame(self._point_at(u, v, w), self._u_direction, self._frame_y)


class UVGrid(_LinearGrid):
    """A two-coordinate planar grid in 3D with independent U and V directions.

    Parameters
    ----------
    u, v
        Labelled signed distances along the corresponding unit directions.
    origin
        Point corresponding to U = V = 0.
    u_direction, v_direction
        Independent directions in 3D. They are normalized on input.
    up
        Optional vector selecting the side of the U/V plane for local Z in
        node frames and default span roll. By default U cross V defines it.
    name
        Optional name of the grid.

    """

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        *,
        origin: _PointInput = (0, 0, 0),
        u_direction: VectorInput = (1, 0, 0),
        v_direction: VectorInput = (0, 1, 0),
        up: Union[VectorInput, None] = None,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(u, v, None, origin=origin, u_direction=u_direction, v_direction=v_direction, up=up, name=name)

    @classmethod
    def from_spacing(
        cls,
        u_labels: _Labels,
        v_labels: _Labels,
        *,
        u_spacing: _Spacing = 1.0,
        v_spacing: _Spacing = 1.0,
        origin: _PointInput = (0, 0, 0),
        u_direction: VectorInput = (1, 0, 0),
        v_direction: VectorInput = (0, 1, 0),
        up: Union[VectorInput, None] = None,
        name: Union[str, None] = None,
    ) -> Self:
        """Create a grid from mark labels or counts and uniform or varying spacings.

        The first mark on each axis has coordinate zero. The origin and
        direction settings follow `UVGrid`.

        """
        return cls(
            marks_from_spacing(u_labels, u_spacing),
            marks_from_spacing(v_labels, v_spacing),
            origin=origin,
            u_direction=u_direction,
            v_direction=v_direction,
            up=up,
            name=name,
        )


class UVWGrid(_LinearGrid):
    """A three-coordinate grid with independent linear directions in 3D.

    Parameters
    ----------
    u, v, w
        Labelled signed distances along the corresponding unit directions.
    origin
        Point corresponding to U = V = W = 0.
    u_direction, v_direction, w_direction
        Three independent directions in 3D. They are normalized on input.
    up
        Optional vector selecting the side of the U/V plane for local Z in
        node frames and default U and V span roll. By default U cross V defines it.
    name
        Optional name of the grid.

    """

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Mapping[str, float],
        *,
        origin: _PointInput = (0, 0, 0),
        u_direction: VectorInput = (1, 0, 0),
        v_direction: VectorInput = (0, 1, 0),
        w_direction: VectorInput = (0, 0, 1),
        up: Union[VectorInput, None] = None,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(u, v, w, origin=origin, u_direction=u_direction, v_direction=v_direction, w_direction=w_direction, up=up, name=name)

    @classmethod
    def from_spacing(
        cls,
        u_labels: _Labels,
        v_labels: _Labels,
        w_labels: _Labels,
        *,
        u_spacing: _Spacing = 1.0,
        v_spacing: _Spacing = 1.0,
        w_spacing: _Spacing = 1.0,
        origin: _PointInput = (0, 0, 0),
        u_direction: VectorInput = (1, 0, 0),
        v_direction: VectorInput = (0, 1, 0),
        w_direction: VectorInput = (0, 0, 1),
        up: Union[VectorInput, None] = None,
        name: Union[str, None] = None,
    ) -> Self:
        """Create a grid from mark labels or counts and uniform or varying spacings.

        The first mark on each axis has coordinate zero. The origin and
        direction settings follow `UVWGrid`.

        """
        return cls(
            marks_from_spacing(u_labels, u_spacing),
            marks_from_spacing(v_labels, v_spacing),
            marks_from_spacing(w_labels, w_spacing),
            origin=origin,
            u_direction=u_direction,
            v_direction=v_direction,
            w_direction=w_direction,
            up=up,
            name=name,
        )
