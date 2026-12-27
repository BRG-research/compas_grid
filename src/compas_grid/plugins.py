"""Registration hooks for COMPAS Scene and Desktop."""

from compas.plugins import plugin


@plugin(category="factories")
def register_scene_objects() -> None:
    """Register the stable scene object for all grid implementations."""
    from compas.scene import register_sceneobject_type

    from .grid import Grid
    from .scene import GridObject

    register_sceneobject_type(Grid, GridObject)


@plugin(category="factories", requires=["compas_desktop"])
def register_scene_operations() -> None:
    """Register the Desktop drawing operation when Desktop is installed."""
    from ._desktop import register_desktop_operations

    register_desktop_operations()
