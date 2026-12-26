"""Labelled spatial grids and rigid placement transformations."""

from .cartesian import CartesianGrid
from .grid import Grid
from .grid import GridAxis
from .grid import GridCoordinates
from .grid import GridEdge
from .grid import GridFace
from .grid import GridNode
from .grid import GridPlacement
from .linear import UVGrid
from .linear import UVWGrid
from .linear import marks_from_spacing
from .surface import SurfaceGrid

__version__ = "0.6.7"

__all__ = ["CartesianGrid", "Grid", "GridAxis", "GridCoordinates", "GridEdge", "GridFace", "GridNode", "GridPlacement", "SurfaceGrid", "UVGrid", "UVWGrid", "marks_from_spacing"]
