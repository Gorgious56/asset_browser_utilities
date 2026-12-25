# Regression guard for: Remove Empty ignored linked subfolders, and could rewrite a file above a user library
# Structural cause: fixed at module/catalog/operator/remove_empty.py
import os
import shutil

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.module.catalog.operator.remove_empty import remove_empty_catalogs
from asset_browser_utilities.module.catalog.test.remove_empty_library import _make_library
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def _catalogs_of(folder):
    helper = CatalogsHelper(folder / CatalogsHelper.CATALOGS_FILENAME)
    return {line.split(":")[0] for line in helper.iterate_over_catalogs()}


def test_catalogs_used_in_a_symlinked_subfolder_are_kept(filepath):
    library, first, second = _make_library()
    outside = library.parent / f"{library.name}_outside"
    shutil.move(library / "sub", outside)
    os.symlink(outside, library / "sub", target_is_directory=True)
    os.symlink(library, outside / "loop", target_is_directory=True)
    bpy.ops.wm.read_homefile(use_empty=True)

    remove_empty_catalogs(library / CatalogsHelper.CATALOGS_FILENAME)

    assert _catalogs_of(library) == {first, second}


def test_a_definition_file_above_the_user_library_is_left_alone(filepath):
    parent, first, second = _make_library()
    library = parent / "sub"
    libraries = bpy.context.preferences.filepaths.asset_libraries
    libraries.new(name="test", directory=str(library))
    CatalogsHelper(parent / CatalogsHelper.CATALOGS_FILENAME).add_catalog_to_catalog_file("unused", "u", "u")
    get_from_cache(LibraryExportSettings).library_user_path = libraries[-1].path
    get_from_cache(LibraryExportSettings).source = LibraryType.UserLibrary.value
    try:
        bpy.ops.abu.catalog_remove_empty("EXEC_DEFAULT")
    finally:
        bpy.ops.preferences.asset_library_remove(index=len(libraries) - 1)

    assert _catalogs_of(parent) == {first, second, "unused"}
