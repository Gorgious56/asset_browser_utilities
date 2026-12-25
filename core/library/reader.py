"""Read the assets of a .blend file without opening it, so the current session is left untouched."""

from contextlib import contextmanager
from pathlib import Path

import bpy

from asset_browser_utilities.core.library.tool import iterate_over_containers


@contextmanager
def assets_of_blend_file(filepath):
    """Yield (container name, data-block) for each local asset of a file, eg. ("materials", material).

    The data-blocks are only valid inside the `with` block.
    The current file is read from memory, including its unsaved changes.
    Raises OSError if the file cannot be read.
    """
    if bpy.data.filepath and Path(filepath) == Path(bpy.data.filepath):
        yield [(name, block) for name, block in iterate_over_containers() if block.asset_data and not block.library]
        return
    with bpy.data.temp_data() as data:
        with data.libraries.load(str(filepath), assets_only=True) as (source, target):
            # `dir` also lists the version of the file, which is not a container
            container_names = [name for name in dir(source) if isinstance(getattr(source, name), list)]
            for name in container_names:
                setattr(target, name, getattr(source, name))
        yield [(name, block) for name in container_names for block in getattr(target, name) if block is not None]
