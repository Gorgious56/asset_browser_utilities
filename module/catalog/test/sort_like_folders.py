# Regression guard for: Create From Folders stopped with an error on every file
# Structural cause: fixed at module/catalog/operator/sort_like_folders.py::CatalogSortLikeFoldersOperatorProperties:
# what the processes need is derived from the run settings, not kept on a Python attribute
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.reader import assets_of_blend_file
from asset_browser_utilities.core.operator.tool import BatchFolderOperator
from asset_browser_utilities.core.test.process import can_start_blender, wait_for_batch
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.sort_like_folders import CatalogSortLikeFoldersOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def _save_material_asset(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.data.materials.new(filepath.stem).asset_mark()
    filepath.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def _run_as_the_operator_does(op_props, files):
    window_manager = SimpleNamespace(event_timer_add=lambda **_: None, modal_handler_add=lambda _: None)
    context = SimpleNamespace(window=None, window_manager=window_manager)
    dialog = BatchFolderOperator()
    dialog.process_selected_files(context, files)
    wait_for_batch()
    return dialog._batch


def test_each_asset_goes_to_the_catalog_of_its_folder(filepath):
    if not can_start_blender():
        return
    op_props = TestOperator(filepath, CatalogSortLikeFoldersOperatorProperties, filter_assets=True).op_props
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [root / "chairs" / "first.blend", root / "chairs" / "second.blend", root / "loose.blend"]
    for file in files:
        _save_material_asset(file)
    settings = get_from_cache(LibraryExportSettings)
    settings.source = LibraryType.FolderExternal.value
    settings.folder = str(root)

    batch = _run_as_the_operator_does(op_props, files)

    assert not batch.queue.failed
    lines = list(CatalogsHelper(root / CatalogsHelper.CATALOGS_FILENAME).iterate_over_catalogs())
    assert [line.split(":")[1] for line in lines] == ["chairs"]
    chairs_id = lines[0].split(":")[0]
    catalog_ids = {}
    for file in files:
        with assets_of_blend_file(file) as assets:
            catalog_ids.update({file.stem: asset.asset_data.catalog_id for _, asset in assets})
    assert catalog_ids["first"] == catalog_ids["second"] == chairs_id
    assert catalog_ids["loose"] != chairs_id


def test_a_user_library_writes_its_own_catalog_file_not_one_above_it(filepath):
    op_props = TestOperator(filepath, CatalogSortLikeFoldersOperatorProperties, filter_assets=True).op_props
    parent = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    CatalogsHelper(parent / CatalogsHelper.CATALOGS_FILENAME).create_catalog_file()
    root = parent / "library"
    (root / "chairs").mkdir(parents=True)
    libraries = bpy.context.preferences.filepaths.asset_libraries
    library = libraries.new(name="Test library", directory=str(root))
    try:
        settings = get_from_cache(LibraryExportSettings)
        settings.source = LibraryType.UserLibrary.value
        settings.library_user_path = library.path

        op_props.prepare([root / "chairs" / "first.blend"])
    finally:
        libraries.remove(library)

    assert (root / CatalogsHelper.CATALOGS_FILENAME).exists()
    assert not list(CatalogsHelper(parent / CatalogsHelper.CATALOGS_FILENAME).iterate_over_catalogs())


def test_a_new_catalog_does_not_join_a_last_line_without_line_break(filepath):
    TestOperator(filepath, CatalogSortLikeFoldersOperatorProperties)
    catalog_filepath = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / CatalogsHelper.CATALOGS_FILENAME
    catalog_filepath.write_text("VERSION 1\n\n11111111-1111-1111-1111-111111111111:chairs:chairs")

    CatalogsHelper(catalog_filepath).ensure_or_create_catalog_definition("tables")

    lines = CatalogsHelper(catalog_filepath).iterate_over_catalogs()
    assert [line.split(":")[1] for line in lines] == ["chairs", "tables"]
