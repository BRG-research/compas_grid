# Changelog - Development Branch

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

- Add a `viz` installation extra for COMPAS Desktop.
- Add two- and three-coordinate linear grids, spacing constructors, grid topology queries, and explicit span and face anchors.
- Add a grid scene object with separate node and line display, and visualize both examples in COMPAS Desktop.
- Add serializable metadata for grid nodes, edges, and faces, with bulk assignment and query filters.

### Changed

- Provide typed Cartesian and parametric surface grids, with serializable node, span, and face placements.
- Manage package dependencies and development tools in `pyproject.toml`.
- Build the documentation with MkDocs and use compas-actions v2 for CI and releases.
- Access NURBS and Breps through `compas.geometry` and its geometry plugins.

### Removed

- Removed building models and structural elements from the package. `compas_grid` now depends only on COMPAS and its typing support.
- Removed Rhino and Grasshopper integration scripts and the Rhino project configuration.

## [0.6.7] 2025-03-12

### Added

### Changed

### Removed

## [0.6.6] 2025-03-12

### Added

### Changed

- Test

### Removed


## [0.6.5] 2025-03-12

### Added

### Changed

- Test

### Removed


## [0.6.4] 2025-03-12

### Added

- Add transformation to gridmodel serialization.

### Changed

### Removed


## [0.6.3] 2025-03-12

### Added

### Changed

- Test

### Removed


## [0.6.1] 2025-03-12

### Added

### Changed

- Test

### Removed


## [0.6.0] 2025-03-12

### Added

### Changed

- Test

### Removed

## [0.5.0] 2025-03-12

### Added

### Changed
-   Alignment with compas_model transformations.

### Removed


## [0.3.0] 2025-01-22

### Added

### 

-   Preparation for CARBCOMN workshop.

### Removed


## [0.2.0] 2025-01-21

### Added

-   Added data-structures:`datastrucuture.cell_network`, `element_beam`, `element_column_head`, `element_column`, `element_plate`, `interface_cutter`, `model`.
-   Added shapes: `shape_column_head`
-   Added examples: `docs\examples\json_to_grid.py`

### Changed

### Removed

