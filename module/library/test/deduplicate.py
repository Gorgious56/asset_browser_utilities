# Regression guard for: Link and Update stopped with an error on every file
# Structural cause: fixed at module/library/link/prop.py::AssetLibraryDummy: the root assets are read from what the run
# settings carry to the processes, not from a Python attribute
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.prop import CurrentOperatorProperty
from asset_browser_utilities.core.operator.tool import BatchFolderOperator
from asset_browser_utilities.core.process.batch import get_running_batch
from asset_browser_utilities.core.test.process import can_start_blender, wait_for_batch
from asset_browser_utilities.module.library.link.operator.link import AssetLinkOperatorProperties
from asset_browser_utilities.module.library.link.operator.relocate import AssetLinkRelocateOperatorProperties
from asset_browser_utilities.module.library.link.operator.update import AssetUpdateOperatorProperties
from asset_browser_utilities.module.tag.prop import ASSET_TAG_UUID_PREFIX


def _save(filepath, *materials):
    """Each material is (name, uuid, roughness). A mesh uses it, as a model would."""
    bpy.ops.wm.read_homefile(use_empty=True)
    for name, uuid, roughness in materials:
        material = bpy.data.materials.new(name)
        material.asset_mark()
        material.asset_data.tags.new(f"{ASSET_TAG_UUID_PREFIX}:{uuid}")
        material.roughness = roughness
        mesh = bpy.data.meshes.new(f"user of {name}")
        mesh.use_fake_user = True
        mesh.materials.append(material)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def _materials_used(filepath):
    """{mesh: (roughness of its material, file it is linked from)}"""
    bpy.ops.wm.open_mainfile(filepath=str(filepath))
    used = {}
    for mesh in bpy.data.meshes:
        material = mesh.materials[0]
        source = Path(bpy.path.abspath(material.library.filepath)).name if material.library else None
        used[mesh.name] = (round(material.roughness, 2), source)
    return used


def _run(props_class, folder, name_filter="", **settings):
    """Run the operator on a user library, as its dialog does."""
    libraries = bpy.context.preferences.filepaths.asset_libraries
    library = libraries.new(name="Test library", directory=str(folder))
    try:
        get_from_cache(CurrentOperatorProperty).class_name = str(props_class)
        files_settings = get_from_cache(LibraryExportSettings)
        files_settings.source = LibraryType.UserLibrary.value
        files_settings.library_user_path = library.path
        files_settings.filter_files_names.active = files_settings.filter_date.active = False
        filters = get_from_cache(AssetFilterSettings)
        filters.init_asset_filter_settings(filter_assets=True, filter_selection=False)
        filters.filter_name.active = bool(name_filter)
        filters.filter_name.value = name_filter
        props = get_from_cache(props_class)
        for name, value in settings.items():
            setattr(props, name, value)
        window_manager = SimpleNamespace(event_timer_add=lambda **_: None, modal_handler_add=lambda _: None)
        context = SimpleNamespace(window=None, window_manager=window_manager)
        dialog = BatchFolderOperator()  # Blender only creates operators itself: this stands in for one
        dialog.process_selected_files(context, dialog.get_files_to_process())
        batch = get_running_batch()
        wait_for_batch()
        assert not batch.queue.failed
    finally:
        libraries.remove(library)


def test_link_replaces_a_copy_with_a_link_to_the_file_of_the_asset(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    _save(folder / "scene.blend", ("Wood", "1", 0.1), ("Steel", "2", 0.3))

    _run(AssetLinkOperatorProperties, folder)

    assert _materials_used(folder / "scene.blend") == {
        "user of Wood": (0.9, "wood.blend"),
        "user of Steel": (0.3, None),
    }
    assert _materials_used(folder / "wood.blend") == {"user of Wood": (0.9, None)}


def _update(*materials_of_scene, link_back=False):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    _save(folder / "scene.blend", *materials_of_scene)
    _run(AssetUpdateOperatorProperties, folder, link_back=link_back)
    return folder


def test_update_gives_the_file_of_the_asset_the_version_of_a_copy(filepath):
    if not can_start_blender():
        return

    folder = _update(("Wood", "1", 0.1), ("Steel", "2", 0.3))

    assert _materials_used(folder / "wood.blend") == {"user of Wood": (0.1, None)}
    assert _materials_used(folder / "scene.blend")["user of Wood"] == (0.1, None)


def test_update_with_link_back_replaces_the_copy_with_a_link(filepath):
    if not can_start_blender():
        return

    folder = _update(("Wood", "1", 0.1), ("Steel", "2", 0.3), link_back=True)

    assert _materials_used(folder / "scene.blend")["user of Wood"] == (0.1, "wood.blend")


def test_update_takes_the_copy_and_leaves_its_variant_alone(filepath):
    if not can_start_blender():
        return

    folder = _update(("Wood dark", "1", 0.2), ("Wood", "1", 0.1), link_back=True)

    assert _materials_used(folder / "wood.blend") == {"user of Wood": (0.1, None)}
    assert _materials_used(folder / "scene.blend")["user of Wood dark"] == (0.2, None)


def test_update_leaves_the_assets_the_filters_exclude(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    _save(folder / "oak.blend", ("Oak", "3", 0.5))
    _save(folder / "scene.blend", ("Wood", "1", 0.1), ("Oak", "3", 0.2))

    _run(AssetUpdateOperatorProperties, folder, name_filter="Wood", link_back=False)

    assert _materials_used(folder / "wood.blend") == {"user of Wood": (0.1, None)}
    assert _materials_used(folder / "oak.blend") == {"user of Oak": (0.5, None)}


def test_relocate_links_again_to_the_moved_asset_and_not_to_a_stale_copy(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    _save(folder / "scene.blend", ("Wood", "1", 0.1), ("Steel", "2", 0.3))
    _run(AssetLinkOperatorProperties, folder)
    _save(folder / "a_old.blend", ("Wood", "1", 0.05), ("Wood dark", "1", 0.2))
    (folder / "moved").mkdir()
    (folder / "wood.blend").rename(folder / "moved" / "wood.blend")

    _run(AssetLinkRelocateOperatorProperties, folder)

    assert _materials_used(folder / "scene.blend")["user of Wood"] == (0.9, "wood.blend")


def test_update_does_nothing_when_several_copies_differ(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    for name, roughness in (("old scene.blend", 0.9), ("new scene.blend", 0.1)):
        _save(folder / name, ("Wood", "1", roughness), ("Steel", "2", 0.3))
    library = _library_of()
    libraries = bpy.context.preferences.filepaths.asset_libraries
    added = libraries.new(name="Test library", directory=str(folder))
    try:
        get_from_cache(LibraryExportSettings).library_user_path = added.path
        library.populate()
    finally:
        libraries.remove(added)

    assert library.assets_to_update(str(folder / "wood.blend")) == []


def _save_object(filepath, location):
    bpy.ops.wm.read_homefile(use_empty=True)
    chair = bpy.data.objects.new("Chair", bpy.data.meshes.new("Chair"))
    chair.asset_mark()
    chair.asset_data.tags.new(f"{ASSET_TAG_UUID_PREFIX}:5")
    chair.location = location
    room = bpy.data.collections.new("Room")
    bpy.context.scene.collection.children.link(room)
    room.objects.link(chair)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def test_link_keeps_an_object_that_was_already_linked_at_the_root(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save_object(folder / "Chair.blend", (0, 0, 0))
    _save_object(folder / "scene.blend", (5, 6, 7))
    with bpy.data.libraries.load(str(folder / "Chair.blend"), link=True) as (_, data_to):
        data_to.objects = ["Chair"]
    bpy.context.scene.collection.objects.link(data_to.objects[0])
    bpy.ops.wm.save_mainfile()

    _run(AssetLinkOperatorProperties, folder)

    assert sorted(name for _, name, _, _ in _placed_objects(folder / "scene.blend")) == ["Chair", "Chair"]


def test_a_linked_object_keeps_the_constraints_and_visibility_of_its_copy(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save_object(folder / "Chair.blend", (0, 0, 0))
    _save_object(folder / "scene.blend", (5, 6, 7))
    for file in ("Chair.blend", "scene.blend"):
        bpy.ops.wm.open_mainfile(filepath=str(folder / file))
        bpy.data.objects["Chair"].constraints.new("LIMIT_ROTATION").name = "Upright"
        bpy.ops.wm.save_mainfile()
    chair = bpy.data.objects["Chair"]
    chair.constraints["Upright"].influence = 0.25
    chair.constraints["Upright"].use_limit_x = True
    chair.constraints.new("LIMIT_LOCATION").name = "Keep on floor"
    chair.delta_location = (1, 0, 0)
    chair.hide_render = True
    bpy.ops.wm.save_mainfile()

    _run(AssetLinkOperatorProperties, folder)

    bpy.ops.wm.open_mainfile(filepath=str(folder / "scene.blend"))
    (linked,) = bpy.data.collections["Room"].objects
    assert [c.name for c in linked.constraints] == ["Upright", "Keep on floor"]
    assert (linked.constraints["Upright"].influence, linked.constraints["Upright"].use_limit_x) == (0.25, True)
    assert tuple(linked.delta_location) == (1, 0, 0)
    assert linked.hide_render


def _save_collection(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    set_dressing = bpy.data.collections.new("Desk")
    set_dressing.asset_mark()
    set_dressing.asset_data.tags.new(f"{ASSET_TAG_UUID_PREFIX}:6")
    room = bpy.data.collections.new("Room")
    bpy.context.scene.collection.children.link(room)
    room.children.link(set_dressing)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def test_a_linked_collection_is_not_also_added_at_the_root(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save_collection(folder / "Desk.blend")
    _save_collection(folder / "scene.blend")

    _run(AssetLinkOperatorProperties, folder)

    bpy.ops.wm.open_mainfile(filepath=str(folder / "scene.blend"))
    assert [c.name for c in bpy.context.scene.collection.children] == ["Room"]
    assert [c.library is not None for c in bpy.data.collections["Room"].children] == [True]


def test_relocate_does_not_choose_between_two_files(filepath):
    library = _library_of(("Wood", "a/Wood.blend", "1"), ("Wood", "b/Wood.blend", "1"))
    wanted = library.assets[0]

    assert library.location_of(wanted) is None


def _save_wood_using_grain(filepath, *asset_names):
    """A material and the node group it uses, each marked as an asset when named in `asset_names`."""
    bpy.ops.wm.read_homefile(use_empty=True)
    grain = bpy.data.node_groups.new("Grain", "ShaderNodeTree")
    wood = bpy.data.materials.new("Wood")
    wood.use_nodes = True
    wood.node_tree.nodes.new("ShaderNodeGroup").node_tree = grain
    for data_block, uuid in ((wood, "1"), (grain, "2")):
        data_block.use_fake_user = True
        if data_block.name in asset_names:
            data_block.asset_mark()
            data_block.asset_data.tags.new(f"{ASSET_TAG_UUID_PREFIX}:{uuid}")
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def _sources(folder):
    library = _library_of()
    libraries = bpy.context.preferences.filepaths.asset_libraries
    added = libraries.new(name="Test library", directory=str(folder))
    try:
        get_from_cache(LibraryExportSettings).library_user_path = added.path
        library.populate()
    finally:
        libraries.remove(added)
    return sorted((Path(a.filepath).name, a.name) for a in library.assets if a.is_source)


def test_an_export_that_brings_a_dependency_is_still_a_source(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save_wood_using_grain(folder / "Wood.blend", "Wood", "Grain")
    bpy.data.materials.remove(bpy.data.materials["Wood"])
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Grain.blend"))

    assert _sources(folder) == [("Grain.blend", "Grain"), ("Wood.blend", "Wood")]


def test_a_dependency_without_its_own_file_leaves_no_source(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save_wood_using_grain(folder / "Wood.blend", "Wood", "Grain")

    assert _sources(folder) == []


def test_a_file_that_also_holds_an_unrelated_asset_is_not_a_source(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder / "Wood.blend", ("Wood", "1", 0.9), ("Steel", "2", 0.3))
    _save(folder / "Steel.blend", ("Steel", "2", 0.3))

    assert _sources(folder) == [("Steel.blend", "Steel")]


def test_update_leaves_an_export_holding_dependencies_and_ignores_what_it_brought(filepath):
    library = _library_of(
        ("Wood", "Wood.blend", "1"),
        ("Grain", "Wood.blend", "2"),
        ("Grain", "Grain.blend", "2"),
        ("Wood", "scene.blend", "1"),
    )
    library.assets[1].is_dependency = True
    library.mark_sources()

    assert [source.name for _, source in library.assets_to_link("scene.blend")] == ["Wood"]
    assert library.assets_to_update("Wood.blend") == []
    assert library.assets_to_update("Grain.blend") == []


def test_an_asset_its_dependency_points_back_to_is_still_a_source(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    bpy.ops.wm.read_homefile(use_empty=True)
    chair, seat = bpy.data.objects.new("Chair", None), bpy.data.objects.new("Seat", None)
    chair.constraints.new("COPY_LOCATION").target = seat
    seat.constraints.new("COPY_ROTATION").target = chair
    chair.asset_mark()
    for o in (chair, seat):
        bpy.context.scene.collection.objects.link(o)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "Chair.blend"))

    assert _sources(folder) == [("Chair.blend", "Chair")]


def _placed_objects(filepath):
    bpy.ops.wm.open_mainfile(filepath=str(filepath))
    return [
        (collection.name, o.name, tuple(round(v) for v in o.location), Path(o.data.library.filepath).parent.name)
        for collection in (bpy.context.scene.collection, *bpy.data.collections)
        for o in collection.objects
    ]


def test_a_linked_object_stays_where_its_copy_was_even_after_a_relocate(filepath):
    if not can_start_blender():
        return
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "library"
    (folder / "moved").mkdir(parents=True)
    _save_object(folder / "Chair.blend", (0, 0, 0))
    _save_object(folder / "scene.blend", (5, 6, 7))

    _run(AssetLinkOperatorProperties, folder)
    linked = _placed_objects(folder / "scene.blend")
    (folder / "Chair.blend").rename(folder / "moved" / "Chair.blend")
    _run(AssetLinkRelocateOperatorProperties, folder)

    assert linked == [("Room", "Chair", (5, 6, 7), "library")]
    assert _placed_objects(folder / "scene.blend") == [("Room", "Chair", (5, 6, 7), "moved")]


def _library_of(*assets):
    """Fill the library of an operation with (name, file, uuid) assets."""
    library = get_from_cache(AssetLinkOperatorProperties).library
    library.assets.clear()
    for name, file, uuid in assets:
        library.assets.add().init(file, "material", name, "materials", uuid)
    library.mark_sources()
    return library


def test_two_source_files_of_an_asset_are_not_swapped(filepath):
    library = _library_of(("Wood", "a/Wood.blend", "1"), ("Wood", "b/Wood.blend", "1"))

    assert library.assets_to_update("a/Wood.blend") == []


def test_a_scene_that_only_holds_an_asset_is_not_taken_for_its_source(filepath):
    library = _library_of(("Wood", "Wood.blend", "1"), ("Wood", "scene.blend", "1"))

    assert [source.filepath for _, source in library.assets_to_link("scene.blend")] == ["Wood.blend"]
    assert library.assets_to_link("Wood.blend") == []


def test_link_does_not_take_a_variant_for_a_copy(filepath):
    library = _library_of(("Wood", "wood.blend", "1"), ("Wood dark", "scene.blend", "1"), ("Steel", "scene.blend", "2"))

    assert [copy.name for copy, _ in library.assets_to_link("scene.blend")] == []


def test_these_operations_refuse_to_run_outside_a_user_library(filepath):
    get_from_cache(LibraryExportSettings).source = LibraryType.FileCurrent.value
    try:
        result = bpy.ops.abu.asset_link_relocate("EXEC_DEFAULT")
    except RuntimeError:  # How an error report reaches a script
        result = {"CANCELLED"}

    assert result == {"CANCELLED"}
