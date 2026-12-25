import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.tool import iterate_over_containers
from asset_browser_utilities.module.asset.tool import is_asset
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


CATALOG_FROM_UUID = "6a287106-5984-4db7-ae6d-b02ff955b0ac"
CATALOG_TO_UUID = "02c809ff-cf34-473b-b348-1eadcdd87472"


def all_assets_in_specific_catalog_container_and_name(uuid):
    return [
        (name, block.name)
        for name, block in iterate_over_containers()
        if is_asset(block) and block.asset_data.catalog_id == uuid
    ]


def assert_that_asset_is_in_catalog(asset, uuid):
    assert (
        asset.catalog_id == uuid
    ), f"{repr(asset)}'s catalog should be '{uuid}' instead of '{asset.catalog_id}'"


def _save_file_using_a_catalog(filepath, catalog_tree):
    bpy.ops.wm.read_homefile(use_empty=True)
    material = bpy.data.materials.new(catalog_tree)
    material.asset_mark()
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))
    uuid = CatalogsHelper().ensure_or_create_catalog_definition(catalog_tree)
    material.asset_data.catalog_id = uuid
    bpy.ops.wm.save_mainfile()
    return uuid


def make_library():
    # The catalog helper reads this setting, which an earlier test may have left on external files
    get_from_cache(LibraryExportSettings).source = LibraryType.FileCurrent.value
    library = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    (library / "sub").mkdir()
    CatalogsHelper(library / CatalogsHelper.CATALOGS_FILENAME).create_catalog_file()
    first = _save_file_using_a_catalog(library / "first.blend", "first")
    second = _save_file_using_a_catalog(library / "sub" / "second.blend", "second")
    return library, first, second
