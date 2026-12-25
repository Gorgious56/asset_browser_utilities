# Regression guard for: Remove Empty deleted the catalogs used by the other files of the library
# Structural cause: fixed at module/catalog/operator/remove_empty.py::remove_empty_catalogs
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.remove_empty import CatalogRemoveEmptyOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper, all_catalogs


def _save_file_using_a_catalog(filepath, catalog_tree):
    bpy.ops.wm.read_homefile(use_empty=True)
    material = bpy.data.materials.new(catalog_tree)
    material.asset_mark()
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))
    uuid = CatalogsHelper().ensure_or_create_catalog_definition(catalog_tree)
    material.asset_data.catalog_id = uuid
    bpy.ops.wm.save_mainfile()
    return uuid


def _make_library():
    # The catalog helper reads this setting, which an earlier test may have left on external files
    get_from_cache(LibraryExportSettings).source = LibraryType.FileCurrent.value
    library = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    (library / "sub").mkdir()
    CatalogsHelper(library / CatalogsHelper.CATALOGS_FILENAME).create_catalog_file()
    first = _save_file_using_a_catalog(library / "first.blend", "first")
    second = _save_file_using_a_catalog(library / "sub" / "second.blend", "second")
    return library, first, second


def test_removing_empty_catalogs_keeps_those_used_by_other_files_of_the_library(filepath):
    library, first, second = _make_library()
    test_op = TestOperator(filepath, CatalogRemoveEmptyOperatorProperties)
    bpy.ops.wm.open_mainfile(filepath=str(library / "first.blend"))
    CatalogsHelper().ensure_or_create_catalog_definition("empty")

    test_op.op_props.run_in_file()

    assert {catalog[0] for catalog in all_catalogs()} == {first, second}


def test_removing_empty_catalogs_removes_nothing_if_a_file_cannot_be_read(filepath):
    library, _, _ = _make_library()
    (library / "broken.blend").write_bytes(b"not a blend file")
    test_op = TestOperator(filepath, CatalogRemoveEmptyOperatorProperties)
    bpy.ops.wm.open_mainfile(filepath=str(library / "first.blend"))
    CatalogsHelper().ensure_or_create_catalog_definition("empty")
    catalogs_before = {catalog[0] for catalog in all_catalogs()}

    try:
        test_op.op_props.run_in_file()
    except OSError:
        pass

    assert {catalog[0] for catalog in all_catalogs()} == catalogs_before
