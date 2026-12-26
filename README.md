# COMPAS Grid

COMPAS Grid provides labelled planar, spatial, and surface grids for placing geometry in 3D space. A placement at a node, along a span, or on a grid face resolves to a COMPAS `Frame` or `Transformation`. Applications can save the grid and the placement reference independently.

```python
from compas.geometry import Box
from compas_grid import UVGrid

grid = UVGrid.from_spacing(("A", "B"), ("1", "2"), u_spacing=4, v_spacing=5)
placement = grid.node("B", "2")
box = Box(1).transformed(grid.transformation(placement))
```

Install from the checkout with `python -m pip install .`. On Python 3.12 or newer, use `python -m pip install ".[viz,geometry]"` to run both examples in COMPAS Desktop. The `viz` extra installs Desktop, and `geometry` installs the OCCT plugin for NURBS and Breps. [Installation guide](docs/installation.md)

See the [documentation](https://brg-research.github.io/compas_grid/) and [issue tracker](https://github.com/BRG-research/compas_grid/issues).
