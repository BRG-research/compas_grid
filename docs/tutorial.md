# Place geometry on a grid

A grid node is a tuple of two or three labels in parameter order. Use `node_point` for a labelled node and `point_at` for numeric coordinates between marks. `resolve` returns a placement `Frame` and `transformation` maps local geometry into it.

The examples open their scenes in [COMPAS Desktop](installation.md#compas-desktop-examples). Passing a grid to `Scene.add` creates a [GridObject](api/index.md#compas_grid.scene.GridObject). It displays the grid nodes and lines independently. Curved grid lines follow the surface parameter directions at each normal offset.

## Set up a grid from bay widths

`UVGrid` defines a plane in 3D with independent U and V directions. `UVWGrid` defines a spatial grid with three independent directions. Both accept label-to-distance mappings or construct them for you from a uniform spacing or one width per bay. Pass a mark count for automatic labels or a sequence for labels you choose.

```python
from compas_grid import UVGrid

ground = UVGrid.from_spacing(
    ("A", "B", "C"),
    range(1, 4),
    u_spacing=6.0,
    v_spacing=(4.5, 5.2),
    v_direction=(0, -1, 0),
    up=(0, 0, 1),
    name="Ground",
)
upper = ground.translated((0, 0, 3.2), name="Upper")
for start, end in upper.edges("u", fixed={"v": "1"}):
    placement = upper.span(start, end, at=0.5)
    frame = upper.resolve(placement)
```

The V marks increase toward negative Y. The `up` argument keeps node frames and default span roll upright. If a level has a different layout, construct a separate grid with its own marks. `marks_from_spacing` also lets you build a single axis, including from a nonzero starting coordinate.

## Query the grid and choose a placement

`nodes`, `edges`, and `faces` can hold selected axes at named marks. An edge joins consecutive marks. A span placement can cross several bays along one axis. A face query yields four ordered corner keys. Pass the first corner and the endpoints of its two sides to `face` to specify the placement orientation.

```python
corner, x_end, opposite, y_end = next(upper.faces())
outline = [upper.node_point(key) for key in (corner, x_end, opposite, y_end)]
placement = upper.face(corner, x_end, y_end, at=(0.0, 0.0))
frame = upper.resolve(placement)
```

Span fractions measure along the straight chord between its endpoints. To sample the grid itself, use `gridline`, for example `upper.gridline("u", fixed={"v": "1"})`. Face fractions measure along the two parameter directions. Pass `up` to a span to set its roll explicitly. Offsets and dimensions of elements belong to the geometry being placed.

## Annotate and query grid entities

Attach metadata to a labelled node, an adjacent edge, or an elementary face. Use `set_metadata_for` to annotate a whole iterator result, then use `set_metadata` to replace the values for an individual entity.

```python
upper.set_metadata_for(upper.edges("u", fixed={"v": "1"}), {"role": "facade"})
opening = (("B", "1"), ("C", "1"))
upper.set_metadata(opening, {"role": "opening"})

for edge in upper.edges("u", fixed={"v": "1"}, where={"role": "facade"}):
    placement = upper.span(*edge)
    role = upper.metadata(edge)["role"]
```

`where` matches all supplied key-value pairs. A missing key differs from a key explicitly set to `None`. Metadata accepts JSON values, with `dtype` reserved by COMPAS. Pass an empty dictionary to clear an entity's metadata.

An edge has the same metadata in either direction, and a face has the same metadata in any corner order. Placement frames still use the supplied orientation. Metadata is saved with the grid and follows the entity labels when you move a mark.

## Rotate a spatial grid

The marks are distances from the grid origin along the three grid directions. The example uses an orthogonal layout rotated in space. `CartesianGrid` is also available when you already have an orthonormal `Frame` to define the directions.

<!-- fmt:off -->
```python
--8<-- "docs/examples/cartesian.py"
```
<!-- fmt:on -->

A span starts at its first node with local X pointing toward the second. A face uses two ordered sides from a corner and places the origin at their parameter midpoint. These placements are rigid, so size geometry separately using the distances you need.

## Surface grid

U and V are the parameters of the surface, and optional W marks are signed distances along its local normal. Omit W for a two-coordinate grid on the surface. The two sides of a face and the direction of a span use chords between the evaluated nodes. The default face origin is the evaluated parameter midpoint, which can differ from the centroid of its corners in 3D.

<!-- fmt:off -->
```python
--8<-- "docs/examples/surface.py"
```
<!-- fmt:on -->

## Save references and update a grid

Use `compas.data.json_dump` to save a grid and its `GridPlacement` references. A reference records the grid GUID and its ordered node labels. It can be resolved after loading the grid and references together.

Use `with_moved_mark` to obtain a new grid with the same GUID. References to that grid resolve against the new coordinates. Applications such as COMPAS Model can register the grid by GUID, apply the resulting frame in their own coordinate hierarchy, and decide when dependent geometry needs rebuilding.
