# Regression guard for: Create From Folders stopped with an error on every file
# Structural cause: fixed at module/catalog/operator/sort_like_folders.py::CatalogSortLikeFoldersOperatorProperties:
# what the processes need is derived from the run settings, not kept on a Python attribute
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.reader import assets_of_blend_file
from asset_browser_utilities.core.process.batch import start_batch
from asset_browser_utilities.core.test.process import can_start_blender, wait_for_batch
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.sort_like_folders import CatalogSortLikeFoldersOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def _save_material_asset(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.data.materials.new(filepath.stem).asset_mark()
    filepath.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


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

    op_props.prepare(files)
    batch = start_batch("Test", files)
    wait_for_batch()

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
