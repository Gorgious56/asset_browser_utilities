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
    at_root = _root_of_scene(asset_to_discard)
    linked_before = set(at_root) if at_root is not None else set()
    linked_asset = link_asset(filepath, directory, name, create_liboverrides=create_liboverrides)
    Logger.display(f"Linked Asset '{repr(linked_asset)}' from {filepath}'")
    # Linking also puts it at the root of the scene, one instance too many when it takes the place of a placed one
    if keep_placement and at_root is not None and _is_placed(asset_to_discard):
        if linked_asset not in linked_before and linked_asset in set(at_root):
            at_root.unlink(linked_asset)
    replacement = linked_asset
    # A copy that is itself linked was placed by the file it comes from: only a local object has its own placement
    if keep_placement and isinstance(asset_to_discard, bpy.types.Object) and asset_to_discard.library is None:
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


def _root_of_scene(data_block):
    """What the root of the scene holds of this kind of data, or None if a scene does not hold it."""
    root = bpy.context.scene.collection
    if isinstance(data_block, bpy.types.Object):
        return root.objects
    if isinstance(data_block, bpy.types.Collection):
        return root.children


def _is_placed(data_block):
    if isinstance(data_block, bpy.types.Object):
        return bool(data_block.users_collection)
    parents = [scene.collection for scene in bpy.data.scenes] + list(bpy.data.collections)
    return any(data_block in list(parent.children) for parent in parents)


def _override_in_place_of(linked_object, replaced):
    """A linked object cannot be moved: its library override stays where the copy it replaces was."""
    name = replaced.name
    replaced.name = f"{name}_replaced"  # Leave the name to the override
    override = linked_object.override_create(remap_local_usages=False)
    override.name = name
    for attribute in PLACEMENT_ATTRIBUTES:
        setattr(override, attribute, getattr(replaced, attribute))
    for constraint in replaced.constraints:
        _carry_constraint(constraint, override)
    return override


def _carry_constraint(constraint, override):
    own = override.constraints.get(constraint.name)
    if own is None or own.type != constraint.type:
        override.constraints.copy(constraint)
        return
    # The override has those of the source already: only the settings changed on the copy are left to carry
    for prop in constraint.bl_rna.properties:
        value = getattr(constraint, prop.identifier)
        if not prop.is_readonly and getattr(own, prop.identifier) != value:
            setattr(own, prop.identifier, value)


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
