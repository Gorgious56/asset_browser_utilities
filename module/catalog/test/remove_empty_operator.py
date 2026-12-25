# Regression guard for: Remove Empty on external files only looked at one file at a time
# Structural cause: fixed at module/catalog/operator/remove_empty.py::ABU_OT_catalog_remove_empty
import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.module.catalog.test.remove_empty_library import _make_library
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def test_removing_empty_catalogs_of_an_external_folder_keeps_the_used_ones(filepath):
    library, first, second = _make_library()
    bpy.ops.wm.open_mainfile(filepath=str(library / "first.blend"))
    CatalogsHelper().ensure_or_create_catalog_definition("empty")
    get_from_cache(LibraryExportSettings).source = LibraryType.FolderExternal.value
    get_from_cache(LibraryExportSettings).recursive = False

    bpy.ops.abu.catalog_remove_empty("EXEC_DEFAULT", directory=str(library) + "/", source="folder_external")

    definition_file = CatalogsHelper(library / CatalogsHelper.CATALOGS_FILENAME)
    assert {line.split(":")[0] for line in definition_file.iterate_over_catalogs()} == {first, second}
