import os
from enum import Enum
from pathlib import Path

import bpy

from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.file.path import is_this_current_file


def item_exists(name, _type):
    library = getattr(bpy.data, _type.lower() + "s")
    return library.get(name) is not None


def load_preview(filepath, asset=None):
    if asset is None:
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(filepath))
    else:
        if bpy.app.version >= (3, 2, 0):
            with bpy.context.temp_override(id=asset):
                bpy.ops.ed.lib_id_load_custom_preview(filepath=str(filepath))
        else:
            bpy.ops.ed.lib_id_load_custom_preview({"id": asset}, filepath=str(filepath))
    Logger.display(f"Loaded custom preview from '{filepath}' for asset '{asset.name or 'active asset'}'")


# Values of AssetRepresentation.id_type that are not the name of the type of the data-block
_ID_TYPE_ALIASES = {
    "font": "fonts",
    "greasepencilv3": "grease_pencils",
    "key": "shape_keys",
    "linestyle": "linestyles",
    "meta": "metaballs",
    "particle": "particles",
}


def _container_properties():
    """The containers of bpy.data by name. "all_ids" repeats what the others hold."""
    return {
        name: prop
        for name, prop in bpy.types.BlendData.bl_rna.properties.items()
        if prop.type == "COLLECTION" and name != "all_ids"
    }


def _containers_by_type():
    """Container of bpy.data for each type of data-block, eg. {"material": "materials", "curves": "hair_curves"}."""
    containers = {prop.fixed_type.identifier.lower(): name for name, prop in _container_properties().items()}
    return {**containers, **_ID_TYPE_ALIASES}


def get_directory_name(asset):
    """Name of the type of a data-block, without its variants: a point light is a "light"."""
    containers = _containers_by_type()
    rna_type = asset.bl_rna
    while rna_type.identifier.lower() not in containers:
        rna_type = rna_type.base
    return rna_type.identifier.lower()


def get_blend_data_name_from_directory(directory):
    """Container of bpy.data for a directory name or an AssetRepresentation.id_type."""
    return _containers_by_type()[directory.lower().replace("_", "")]


def get_blend_data_name(asset):
    return _containers_by_type()[get_directory_name(asset)]


def get_files_in_folder(folder, recursive, extension="blend"):
    if isinstance(folder, str):
        folder = Path(folder)
    if recursive:
        return [fp for fp in folder.glob("**/*." + extension) if fp.is_file()]
    else:
        return [fp for fp in folder.glob("*." + extension) if fp.is_file()]


def iterate_blend_files_following_links(folder):
    """Every .blend file of a folder and its subfolders, symbolic links included."""
    visited = set()
    for root, folders, files in os.walk(folder, followlinks=True):
        real_root = os.path.realpath(root)
        if real_root in visited:  # A link that loops back
            folders.clear()
            continue
        visited.add(real_root)
        yield from (Path(root) / name for name in files if name.lower().endswith(".blend"))


def sanitize_library_name(name):
    if "nodetree" in name:
        name = "node_groups"
    elif name == "brushs":
        name = "brushes"
    elif "texture" in name:
        name = "textures"
    if name.endswith("ss"):
        name = name[0:-1]
    return name


class NameConflict(Enum):
    """What to do when appending a data-block whose name is already taken in the current file."""

    REPLACE = "replace"  # The users of the existing one get the new one, then it is removed
    KEEP_EXISTING = "keep_existing"  # Nothing is appended
    KEEP_BOTH = "keep_both"  # The new one is renamed by Blender, eg. "Name.001"


def link_asset(filepath, directory, filename, relative=False, create_liboverrides=False):
    return append_asset(
        filepath,
        directory,
        filename,
        link=True,
        relative=relative,
        create_liboverrides=create_liboverrides,
    )


def append_asset(
    filepath,
    directory,
    asset_name,
    link=False,
    relative=False,
    create_liboverrides=False,
    on_conflict=NameConflict.REPLACE,
    replaces=None,
):
    """Return the appended or linked data-block, or None if there is none."""
    if is_this_current_file(filepath):
        return
    blend_data_name = get_blend_data_name_from_directory(directory)
    # https://blender.stackexchange.com/a/33998/86891
    library = getattr(bpy.data, blend_data_name)
    # Only a local one can be in the way, a linked one of the same name lives in its own namespace
    existing = None if link else library.get((asset_name, None))
    if existing is not None:
        if on_conflict is NameConflict.KEEP_EXISTING:
            return
        if on_conflict is NameConflict.REPLACE:
            existing.name = "__ABU_TEMP_FOR_APPENDING_"  # Free the name for the new one
    with bpy.data.libraries.load(
        str(filepath), link=link, relative=relative, create_liboverrides=create_liboverrides
    ) as (data_from, data_to):
        getattr(data_to, blend_data_name).append(asset_name)

    asset = library[asset_name, str(filepath)] if link else getattr(data_to, blend_data_name)[0]
    if asset is None:  # Not in the file: give its name back to the existing one
        if existing is not None:
            existing.name = asset_name
        return
    replaced = [existing] if on_conflict is NameConflict.REPLACE else []
    if replaces is not None and replaces != existing:
        replaced.append(replaces)
    # Before linking to the scene: the new one may take the place of an old one inside a collection
    for old in replaced:
        if old is not None:
            old.user_remap(asset)
            bpy.data.batch_remove([old])
    if blend_data_name == "objects" and asset.name not in bpy.context.scene.collection.all_objects:
        bpy.context.scene.collection.objects.link(asset)
    elif blend_data_name == "collections" and asset not in bpy.context.scene.collection.children_recursive:
        bpy.context.scene.collection.children.link(asset)
    else:
        asset.use_fake_user = True
    return asset


def iterate_over_containers():
    """Yield (container name, data-block) for every data-block of the current file, eg. ("materials", material)."""
    for name in _container_properties():
        for block in getattr(bpy.data, name):
            yield name, block


def iterate_over_all_containers():
    for _, block in iterate_over_containers():
        yield block
