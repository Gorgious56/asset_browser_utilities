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
    _save(folder / "a_old.blend", ("Wood", "1", 0.05), ("Wood dark", "1", 0.2))
    _save(folder / "wood.blend", ("Wood", "1", 0.9))
    _save(folder / "scene.blend", ("Wood", "1", 0.1), ("Steel", "2", 0.3))
    _run(AssetLinkOperatorProperties, folder)
    (folder / "moved").mkdir()
    (folder / "wood.blend").rename(folder / "moved" / "wood.blend")

    _run(AssetLinkRelocateOperatorProperties, folder)

    assert _materials_used(folder / "scene.blend")["user of Wood"] == (0.9, "wood.blend")


def _library_of(*assets):
    """Fill the library of an operation with (name, file, uuid) assets."""
    library = get_from_cache(AssetLinkOperatorProperties).library
    library.assets.clear()
    library.unique_assets_indices.clear()
    for name, file, uuid in assets:
        library.assets.add().init(file, "material", name, "materials", uuid)
    library.init_unique_assets()
    return library


def test_two_files_that_each_hold_only_an_asset_are_not_swapped(filepath):
    library = _library_of(("Wood", "a.blend", "1"), ("Wood", "b.blend", "1"))

    assert library.assets_to_update("a.blend") == []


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
