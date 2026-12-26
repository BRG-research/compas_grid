"""Place a line on an irregular Cartesian grid and open the scene in Desktop."""

import sys

from compas.colors import Color
from compas.geometry import Line
from compas.scene import Scene
from compas_grid import UVWGrid

grid = UVWGrid.from_spacing(
    ("A", "B", "C"),
    ("1", "2"),
    ("base", "upper"),
    u_spacing=(4, 3),
    v_spacing=5,
    w_spacing=3,
    origin=(10, 20, 0),
    u_direction=(0, 1, 0),
    v_direction=(-1, 0, 0),
)
start = ("A", "1", "upper")
end = ("B", "1", "upper")
placement = grid.span(start, end)

length = grid.node_point(start).distance_to_point(grid.node_point(end))
local_line = Line([0, 0, 0], [length, 0, 0])
placed_line = local_line.transformed(grid.transformation(placement))

print(placed_line)

if "--headless" not in sys.argv:
    from compas_desktop import SceneDocument
    from compas_desktop import Viewer
    from compas_desktop import ViewerConfig
    from compas_desktop.config import ViewportConfig

    scene = Scene("Cartesian grid")
    scene.add(grid, name="Grid", color=Color.from_hex("648BAC"), nodesize=6.0, linewidth=1.5)
    scene.add(placed_line, name="Placed line", color=Color.from_hex("ECA23E"), linewidth=5.0)
    scene.add(grid.resolve(placement), name="Span frame", axislength=0.9, axiswidth=2.0)

    config = ViewerConfig(viewport=ViewportConfig(show_grid=False))
    Viewer(SceneDocument(scene), config=config).show()
