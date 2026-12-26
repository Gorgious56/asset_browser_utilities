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
    with _blend_file(filepath) as (_, assets):
        yield assets


@contextmanager
def assets_and_users_of_blend_file(filepath):
    """Same as `assets_of_blend_file`, with the users of each data-block of the file, to follow dependencies."""
    with _blend_file(filepath) as (data, assets):
        yield assets, data.user_map()


def is_used_by(data_block, user, users):
    """Whether `user` needs `data_block`, directly or not, according to a user map of `bpy.data.user_map`."""
    to_visit, visited = [data_block], set()
    while to_visit:
        for direct_user in users.get(to_visit.pop(), ()):
            if direct_user == user:
                return True
            if direct_user not in visited:
                visited.add(direct_user)
                to_visit.append(direct_user)
    return False


@contextmanager
def _blend_file(filepath):
    if bpy.data.filepath and Path(filepath) == Path(bpy.data.filepath):
        assets = [(name, block) for name, block in iterate_over_containers() if block.asset_data and not block.library]
        yield bpy.data, assets
        return
    with bpy.data.temp_data() as data:
        with data.libraries.load(str(filepath), assets_only=True) as (source, target):
            # `dir` also lists the version of the file, which is not a container
            container_names = [name for name in dir(source) if isinstance(getattr(source, name), list)]
            for name in container_names:
                setattr(target, name, getattr(source, name))
        yield data, [(name, block) for name in container_names for block in getattr(target, name) if block is not None]
