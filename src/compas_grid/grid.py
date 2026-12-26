"""The common interface for labelled grids and placement references."""

from abc import ABC
from abc import abstractmethod
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import Sequence
from itertools import combinations
from itertools import product
from math import isfinite
from operator import index as integer_index
from typing import Literal
from typing import Union
from typing import cast
from typing import overload
from uuid import UUID

from typing_extensions import Self
from typing_extensions import TypeAlias

from compas.data import Data
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Polyline
from compas.geometry import Transformation
from compas.geometry import Vector
from compas.itertools import pairwise
from compas.tolerance import TOL

GridAxis: TypeAlias = Literal["u", "v", "w"]
GridNode: TypeAlias = Union[tuple[str, str], tuple[str, str, str]]
GridCoordinates: TypeAlias = Union[tuple[float, float], tuple[float, float, float]]
GridEdge: TypeAlias = tuple[GridNode, GridNode]
GridFace: TypeAlias = tuple[GridNode, GridNode, GridNode, GridNode]

_Coordinates3: TypeAlias = tuple[float, float, float]
VectorInput: TypeAlias = Union[Vector, Sequence[float]]
_AXES: tuple[GridAxis, GridAxis, GridAxis] = ("u", "v", "w")


def _is_label(value: object) -> bool:
    return isinstance(value, str) and bool(value)


class GridPlacement(Data):
    """Reference a node, an ordered span, or a face with two ordered sides.

    Parameters
    ----------
    grid_guid
        Identity of the grid that resolves this reference.
    nodes
        One node for a node placement, two endpoints for a span, or a corner
        followed by the X-side and Y-side endpoints for a face.
    at
        Optional fraction along a span chord or pair of parameter fractions
        along a face. Defaults to the span start or the face parameter center.
    up
        Optional vector that controls the roll of a span in the grid's
        containing space. The resolved local Z axis points as close to it as
        possible while remaining perpendicular to the chord.

    """

    @property
    def __data__(self) -> dict[str, object]:
        data: dict[str, object] = {"grid_guid": self.grid_guid, "nodes": self.nodes}
        if self.at is not None:
            data["at"] = self.at
        if self._up is not None:
            data["up"] = self.up
        return data

    def __init__(
        self,
        grid_guid: Union[UUID, str],
        nodes: Sequence[Sequence[str]],
        *,
        at: Union[float, Sequence[float], None] = None,
        up: Union[VectorInput, None] = None,
    ) -> None:
        super().__init__()
        if not 1 <= len(nodes) <= 3:
            raise ValueError("A grid placement needs one, two, or three nodes.")
        arity = len(nodes[0])
        keys: list[GridNode] = []
        for node in nodes:
            if isinstance(node, str) or arity not in (2, 3) or len(node) != arity or any(not _is_label(label) for label in node):
                raise ValueError("Grid placement nodes need two or three nonempty labels of the same arity.")
            keys.append(cast(GridNode, tuple(node)))

        anchor: Union[float, tuple[float, float], None] = None
        if at is not None:
            if len(keys) == 2 and isinstance(at, (int, float)) and not isinstance(at, bool) and 0 <= at <= 1:
                anchor = float(at)
            elif len(keys) == 3 and isinstance(at, Sequence) and len(at) == 2 and all(not isinstance(value, bool) and 0 <= value <= 1 for value in at):
                anchor = (float(at[0]), float(at[1]))
            else:
                raise ValueError("Use one fraction in [0, 1] for a span or two for a face.")
        if up is not None and len(keys) != 2:
            raise ValueError("An up direction applies only to a span placement.")

        direction = None
        if up is not None:
            x, y, z = up
            direction = Vector(x, y, z)
        if direction is not None and (not all(isfinite(value) for value in direction) or TOL.is_zero(direction.length)):
            raise ValueError("The span up direction must be finite and nonzero.")
        self._grid_guid = str(UUID(str(grid_guid)))
        self._nodes = tuple(keys)
        self._at = anchor
        self._up = direction.unitized() if direction is not None else None

    @property
    def grid_guid(self) -> str:
        """Identity of the referenced grid."""
        return self._grid_guid

    @property
    def nodes(self) -> tuple[GridNode, ...]:
        """Ordered node references."""
        return self._nodes

    @property
    def at(self) -> Union[float, tuple[float, float], None]:
        """Explicit anchor fractions, if supplied."""
        return self._at

    @property
    def up(self) -> Union[Vector, None]:
        """Copy of the explicit span up direction, if supplied."""
        return self._up.copy() if self._up is not None else None


class Grid(Data, ABC):
    """Base class for structured grids with labelled U, V, and optional W coordinates.

    Parameters
    ----------
    u, v, w
        Label-to-coordinate mappings for the grid directions. Coordinates are
        finite and distinct within each axis. Omit W for a two-coordinate grid.
    name
        Optional name of the grid.

    Notes
    -----
    Grid topology follows the ordered marks in parameter space. A placement
    resolves to rigid geometry in the grid's containing space.

    """

    @property
    def __data__(self) -> dict[str, object]:
        return {axis: self.marks(axis) for axis in self.axes}

    def __init__(
        self,
        u: Mapping[str, float],
        v: Mapping[str, float],
        w: Union[Mapping[str, float], None] = None,
        *,
        name: Union[str, None] = None,
    ) -> None:
        super().__init__(name=name)
        self._axes = _AXES if w is not None else _AXES[:2]
        self._marks: dict[GridAxis, dict[str, float]] = {}
        for axis, marks in zip(self._axes, (u, v) if w is None else (u, v, w)):
            if not marks or any(not _is_label(label) for label in marks):
                raise ValueError(f"Grid axis {axis!r} needs nonempty mark labels.")
            if any(isinstance(value, bool) or not isfinite(value) for value in marks.values()):
                raise ValueError(f"Grid axis {axis!r} needs finite coordinates.")
            if len(set(marks.values())) != len(marks):
                raise ValueError(f"Grid axis {axis!r} needs distinct coordinates.")
            self._marks[axis] = dict(sorted(marks.items(), key=lambda item: item[1]))

    @property
    def axes(self) -> tuple[GridAxis, ...]:
        """Grid directions in parameter order."""
        return self._axes

    def marks(self, axis: GridAxis) -> dict[str, float]:
        """Return a copy of the axis marks ordered by coordinate."""
        return dict(self._marks[axis])

    def coordinates(self, node: GridNode) -> GridCoordinates:
        """Look up the numeric coordinates of a labelled node."""
        self._check_arity(node)
        return cast(GridCoordinates, tuple(self._marks[axis][label] for axis, label in zip(self.axes, node)))

    def node_point(self, node: GridNode) -> Point:
        """Evaluate a labelled node in the grid's containing space."""
        return self._point_at(*self._parameters(self.coordinates(node)))

    def node_frame(self, node: GridNode) -> Frame:
        """Evaluate the local reference frame at a labelled node."""
        return self._frame_at(*self._parameters(self.coordinates(node)))

    @overload
    def point_at(self, coordinates: GridCoordinates, /) -> Point: ...

    @overload
    def point_at(self, node: GridNode) -> Point: ...

    def point_at(self, node: Union[GridCoordinates, GridNode]) -> Point:
        """Evaluate numeric grid coordinates, including locations between marks.

        Labelled tuples are also accepted for existing callers. Use
        `node_point` when working with node labels.

        """
        return self._point_at(*self._parameters(self._evaluation_coordinates(node)))

    @overload
    def frame_at(self, coordinates: GridCoordinates, /) -> Frame: ...

    @overload
    def frame_at(self, node: GridNode) -> Frame: ...

    def frame_at(self, node: Union[GridCoordinates, GridNode]) -> Frame:
        """Evaluate the local reference frame at numeric grid coordinates.

        Labelled tuples are also accepted for existing callers. Use
        `node_frame` when working with node labels.

        """
        return self._frame_at(*self._parameters(self._evaluation_coordinates(node)))

    def nodes(self, *, fixed: Union[Mapping[GridAxis, str], None] = None) -> Iterator[GridNode]:
        """Iterate over node keys, optionally holding selected axes at given marks."""
        labels = self._selected_labels(fixed)
        for node in product(*labels):
            yield cast(GridNode, node)

    def neighbors(self, node: GridNode) -> Iterator[GridNode]:
        """Iterate over the preceding and following neighbors on each axis."""
        self.coordinates(node)
        for index, axis in enumerate(self.axes):
            labels = list(self._marks[axis])
            i = labels.index(node[index])
            for j in (i - 1, i + 1):
                if 0 <= j < len(labels):
                    yield self._replace_label(node, index, labels[j])

    def edges(self, axis: Union[GridAxis, None] = None, *, fixed: Union[Mapping[GridAxis, str], None] = None) -> Iterator[GridEdge]:
        """Iterate over edges between consecutive marks, in increasing axis order.

        For example, `edges("u", fixed={"v": "A"})` yields the U edges at V mark A.

        """
        labels = self._selected_labels(fixed)
        for direction in self.axes if axis is None else (axis,):
            index = self.axes.index(direction)
            selections = [pairwise(values) if i == index else ((label, label) for label in values) for i, values in enumerate(labels)]
            for pairs in product(*selections):
                a, b = zip(*pairs)
                yield cast(GridNode, a), cast(GridNode, b)

    def faces(
        self,
        axes: Union[tuple[GridAxis, GridAxis], None] = None,
        *,
        fixed: Union[Mapping[GridAxis, str], None] = None,
    ) -> Iterator[GridFace]:
        """Iterate over ordered quads formed by consecutive marks on two axes.

        The corner order is origin, end of the first side, opposite corner,
        and end of the second side. With no axis pair, iterate over every pair
        of available directions. Hold other directions with `fixed` to select
        one layer.

        """
        labels = self._selected_labels(fixed)
        for first, second in combinations(self.axes, 2) if axes is None else (axes,):
            if first == second:
                raise ValueError("A face needs two distinct grid axes.")
            i, j = self.axes.index(first), self.axes.index(second)
            selections = [pairwise(values) if index in (i, j) else ((label, label) for label in values) for index, values in enumerate(labels)]
            for pairs in product(*selections):
                a, b = zip(*pairs)
                start = cast(GridNode, a)
                yield start, self._replace_label(start, i, b[i]), cast(GridNode, b), self._replace_label(start, j, b[j])

    def gridline(self, axis: GridAxis, *, fixed: Mapping[GridAxis, str], resolution: int = 16) -> Polyline:
        """Sample one grid line by fixing a mark on every other axis.

        The polyline follows the grid mapping through the marks. A curved
        grid line may differ from the straight chord between its endpoints.

        """
        if axis not in self.axes or set(fixed) != set(self.axes) - {axis}:
            raise ValueError("A grid line requires one varying axis and a fixed mark on every other axis.")
        if len(self._marks[axis]) < 2:
            raise ValueError(f"Grid axis {axis!r} needs at least two marks for a grid line.")
        return next(self.polylines(resolution, axis=axis, fixed=fixed))

    def polylines(
        self,
        resolution: int = 16,
        *,
        axis: Union[GridAxis, None] = None,
        fixed: Union[Mapping[GridAxis, str], None] = None,
    ) -> Iterator[Polyline]:
        """Sample grid lines through the marks in each varying direction.

        Parameters
        ----------
        resolution
            Number of intervals between consecutive marks on curved grid lines.
            Linear directions use their marks directly.
        axis
            Optional varying axis. By default, iterate along all varying axes.
        fixed
            Optional labels restricting the lines to a slice of the grid.

        Returns
        -------
        Iterator[Polyline]
            Polylines in U, V, W direction order, in the grid's containing space.

        """
        if isinstance(resolution, bool) or resolution < 1:
            raise ValueError("Grid line resolution must be a positive integer.")
        resolution = integer_index(resolution)
        labels = self._selected_labels(fixed)
        for direction in self.axes if axis is None else (axis,):
            index = self.axes.index(direction)
            if len(labels[index]) < 2:
                continue
            parameters = self._line_parameters(direction, resolution)
            values = [(0.0,) if i == index else tuple(self._marks[key][label] for label in labels[i]) for i, key in enumerate(self.axes)]
            for base in product(*values):
                coordinates = list(base)
                points: list[Point] = []
                for parameter in parameters:
                    coordinates[index] = parameter
                    points.append(self._point_at(*self._parameters(coordinates)))
                yield Polyline(points)

    def node(self, u: str, v: str, w: Union[str, None] = None) -> GridPlacement:
        """Reference the local frame at a node."""
        keys = (u, v) if w is None else (u, v, w)
        self._check_arity(keys)
        return GridPlacement(self.guid, (keys,))

    def span(
        self,
        start: GridNode,
        end: GridNode,
        *,
        at: Union[float, None] = None,
        up: Union[VectorInput, None] = None,
    ) -> GridPlacement:
        """Reference an ordered span along one grid axis.

        `at` is a fraction of the endpoint chord and defaults to the start.
        `up` optionally sets the roll of the resolved frame.

        """
        return GridPlacement(self.guid, (start, end), at=at, up=up)

    def face(
        self,
        corner: GridNode,
        x_end: GridNode,
        y_end: GridNode,
        *,
        at: Union[tuple[float, float], None] = None,
    ) -> GridPlacement:
        """Reference a face using two ordered sides along distinct grid axes.

        `at` gives parameter fractions along the two sides. The default is
        `(0.5, 0.5)`. Use `(0, 0)` for the supplied corner.

        """
        return GridPlacement(self.guid, (corner, x_end, y_end), at=at)

    def resolve(self, placement: GridPlacement) -> Frame:
        """Evaluate a placement as a rigid frame in the grid's containing space.

        A node uses its local frame. A span aligns local X with its chord and
        uses the starting frame for roll when an up direction is omitted. A
        face uses its ordered side chords for orientation and evaluates its
        origin in parameter space.

        """
        if placement.grid_guid != str(self.guid):
            raise ValueError("The placement references a different grid.")

        start, *ends = [self._parameters(self.coordinates(node)) for node in placement.nodes]
        if not ends:
            return self._frame_at(*start)

        x_end = ends[0]
        axis = self._span_axis(start, x_end)
        origin = self._point_at(*start)
        chord = self._point_at(*x_end) - origin
        if TOL.is_zero(chord.length):
            raise ValueError("The first side has coincident endpoints.")
        xaxis = chord.unitized()

        if len(ends) == 1:
            at = placement.at
            if isinstance(at, float):
                origin = origin + chord * at
            up = placement.up
            if up is not None:
                yaxis = up.cross(xaxis)
                if TOL.is_zero(yaxis.length):
                    raise ValueError("The span up direction must be independent of its chord.")
            else:
                reference = self._frame_at(*start)
                yaxis = reference.xaxis if axis == 2 else reference.zaxis.cross(xaxis)
                if TOL.is_zero(xaxis.cross(yaxis).length):
                    # A curved grid can have a chord parallel to its start normal.
                    yaxis = reference.yaxis
            return Frame(origin, xaxis, yaxis)

        y_end = ends[1]
        other_axis = self._span_axis(start, y_end)
        if axis == other_axis:
            raise ValueError("The sides of a grid face must use different axes.")
        yaxis = self._point_at(*y_end) - origin
        if TOL.is_zero(yaxis.length) or TOL.is_zero(xaxis.cross(yaxis.unitized()).length):
            raise ValueError("The face side chords must form a nondegenerate angle.")
        at = placement.at
        a, b = at if isinstance(at, tuple) else (0.5, 0.5)
        center = list(start)
        center[axis] = start[axis] * (1 - a) + x_end[axis] * a
        center[other_axis] = start[other_axis] * (1 - b) + y_end[other_axis] * b
        return Frame(self._point_at(*center), xaxis, yaxis)

    def transformation(self, placement: GridPlacement) -> Transformation:
        """Map world-XY geometry into a placement frame."""
        return Transformation.from_frame(self.resolve(placement))

    def with_moved_mark(self, axis: GridAxis, label: str, coordinate: float) -> Self:
        """Return an updated grid with the same identity and axis ordering.

        Existing placement references resolve against the updated grid.

        """
        marks = self.marks(axis)
        if label not in marks:
            raise KeyError(f"Unknown grid mark {label!r} on axis {axis!r}.")
        order = tuple(marks)
        marks[label] = coordinate
        data = self.__data__
        data[axis] = marks
        updated = type(self).__jsonload__(data, guid=str(self.guid), name=self.name)
        if tuple(updated._marks[axis]) != order:
            raise ValueError("A grid mark cannot cross another mark on the same axis.")
        return updated

    def _selected_labels(self, fixed: Union[Mapping[GridAxis, str], None]) -> tuple[tuple[str, ...], ...]:
        fixed = fixed or {}
        for axis, label in fixed.items():
            if label not in self._marks[axis]:
                raise KeyError(label)
        return tuple((fixed[axis],) if axis in fixed else tuple(self._marks[axis]) for axis in self.axes)

    def _check_arity(self, coordinates: Sequence[object]) -> None:
        if len(coordinates) != len(self.axes):
            raise ValueError(f"This grid requires {len(self.axes)} coordinates in parameter order.")

    def _evaluation_coordinates(self, value: Union[GridCoordinates, GridNode]) -> GridCoordinates:
        self._check_arity(value)
        if all(isinstance(component, str) for component in value):
            return self.coordinates(cast(GridNode, value))
        if not all(isinstance(component, (int, float)) and not isinstance(component, bool) and isfinite(component) for component in value):
            raise ValueError("Grid coordinates must be all finite numbers or all mark labels.")
        return cast(GridCoordinates, value)

    @staticmethod
    def _parameters(coordinates: Sequence[float]) -> _Coordinates3:
        # The evaluation hooks also serve existing three-coordinate subclasses.
        return coordinates[0], coordinates[1], coordinates[2] if len(coordinates) == 3 else 0.0

    @staticmethod
    def _replace_label(node: GridNode, index: int, label: str) -> GridNode:
        return cast(GridNode, (*node[:index], label, *node[index + 1 :]))

    def _line_parameters(self, axis: GridAxis, resolution: int) -> list[float]:
        """Return the sampling parameters along a grid line."""
        return list(self._marks[axis].values())

    @staticmethod
    def _span_axis(start: _Coordinates3, end: _Coordinates3) -> int:
        axes = [i for i, (a, b) in enumerate(zip(start, end)) if a != b]
        if len(axes) != 1:
            raise ValueError("Span endpoints must differ along exactly one grid axis.")
        return axes[0]

    @abstractmethod
    def _point_at(self, u: float, v: float, w: float) -> Point:
        """Map coordinates to a point."""

    @abstractmethod
    def _frame_at(self, u: float, v: float, w: float) -> Frame:
        """Map coordinates to a local frame."""
