import bpy

from asset_browser_utilities.core.library.tool import link_asset, append_asset, get_blend_data_name_from_directory
from asset_browser_utilities.core.log.logger import Logger

from asset_browser_utilities.module.library.tool import ensure_asset_uuid

PLACEMENT_ATTRIBUTES = (
    "parent",
    "parent_type",
    "parent_bone",
    "matrix_parent_inverse",
    "rotation_mode",
    "location",
    "rotation_euler",
    "rotation_quaternion",
    "rotation_axis_angle",
    "scale",
    "delta_location",
    "delta_rotation_euler",
    "delta_rotation_quaternion",
    "delta_scale",
    "hide_viewport",
    "hide_render",
    "hide_select",
)


def replace_asset_with_linked_one(
    asset_to_discard, filepath, directory, name, create_liboverrides=False, keep_placement=False
):
    objects_at_root = set(bpy.context.scene.collection.objects)
    linked_asset = link_asset(filepath, directory, name, create_liboverrides=create_liboverrides)
    Logger.display(f"Linked Asset '{repr(linked_asset)}' from {filepath}'")
    replacement = linked_asset
    # A copy that is itself linked was placed by the file it comes from: only a local object has its own placement
    if keep_placement and isinstance(asset_to_discard, bpy.types.Object) and asset_to_discard.library is None:
        if linked_asset not in objects_at_root and linked_asset in set(bpy.context.scene.collection.objects):
            bpy.context.scene.collection.objects.unlink(linked_asset)  # The override takes the place of the copy
        replacement = _override_in_place_of(linked_asset, asset_to_discard)
    asset_to_discard.asset_clear()
    asset_to_discard.use_fake_user = False
    asset_to_discard.user_remap(replacement)
    Logger.display(f"Remapped users of old asset `{repr(asset_to_discard)}' to {linked_asset.library.filepath}/{repr(linked_asset)}'")

    for library in bpy.data.libraries:
        if library.filepath == filepath:
            new_dummy = library.abu_asset_library_dummy.assets.add()
            new_dummy.filepath = filepath
            new_dummy.directory = directory
            new_dummy.name = name
            new_dummy.uuid = ensure_asset_uuid(linked_asset)
            new_dummy.asset.set(linked_asset)
            break


def _override_in_place_of(linked_object, replaced):
    """A linked object cannot be moved: its library override stays where the copy it replaces was."""
    name = replaced.name
    replaced.name = f"{name}_replaced"  # Leave the name to the override
    override = linked_object.override_create(remap_local_usages=False)
    override.name = name
    for attribute in PLACEMENT_ATTRIBUTES:
        setattr(override, attribute, getattr(replaced, attribute))
    for constraint in replaced.constraints:
        override.constraints.copy(constraint)
    return override


def replace_with_asset_dummy(asset_dummy, asset_to_discard, purge=False):
    new_asset = append_asset(
        asset_dummy.filepath, asset_dummy.directory, asset_dummy.name, replaces=asset_to_discard
    )
    if new_asset is None:
        return False
    if purge:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return True


def link_from_asset_dummy(asset_dummy, asset_to_discard, purge=False):
    filepath, directory, name = (
        asset_dummy.filepath,
        asset_dummy.directory,
        asset_dummy.name,
    )
    replace_asset_with_linked_one(asset_to_discard, filepath, directory, name, keep_placement=True)

    if purge:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
