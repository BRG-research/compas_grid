"""Place a Brep on a NURBS surface grid and open the scene in Desktop."""

import sys

from compas.colors import Color
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import NurbsSurface
from compas.scene import Scene
from compas_grid import SurfaceGrid

# COMPAS control points are ordered as points[v][u].
surface = NurbsSurface.from_points(
    [[[0, 0, 0], [4, 0, 0]], [[0, 3, 0], [4, 3, 2]]],
    degree_u=1,
    degree_v=1,
)
grid = SurfaceGrid(
    {"start": 0.25, "mid": 0.5, "end": 0.75},
    {"near": 0.25, "mid": 0.5, "far": 0.75},
    {"surface": 0, "offset": 0.5},
    surface=surface,
)
placement = grid.node("start", "near", "offset")
marker = Brep.from_box(Box(0.2))
placed_marker = marker.transformed(grid.transformation(placement))
# The OCCT interchange codec writes Breps in millimetres.
placed_marker.units = "mm"

print(grid.resolve(placement))
print(f"Placed marker volume {placed_marker.volume:.3f}")

if "--headless" not in sys.argv:
    from compas_desktop import SceneDocument
    from compas_desktop import Viewer
    from compas_desktop import ViewerConfig
    from compas_desktop.config import ViewportConfig

    scene = Scene("NURBS surface grid")
    scene.add(surface, name="Reference surface", color=Color.from_hex("416D65"), opacity=0.35, show_boundary=False)
    scene.add(grid, name="Grid and normal offsets", color=Color.from_hex("83B4DB"), nodesize=6.0, linewidth=1.5)
    scene.add(placed_marker, name="Placed Brep", color=Color.from_hex("ECA23E"))
    scene.add(grid.resolve(placement), name="Node frame", axislength=0.35, axiswidth=2.0)

    config = ViewerConfig(viewport=ViewportConfig(show_grid=False))
    Viewer(SceneDocument(scene), config=config).show()
