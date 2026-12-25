# Regression guard for: Remove Empty deleted the catalogs used by the other files of the library
# Structural cause: fixed at module/catalog/operator/remove_empty.py::remove_empty_catalogs
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.remove_empty import CatalogRemoveEmptyOperatorProperties
from asset_browser_utilities.module.catalog.test.tool import make_library
from asset_browser_utilities.module.catalog.tool import CatalogsHelper, all_catalogs


def test_removing_empty_catalogs_keeps_those_used_by_other_files_of_the_library(filepath):
    library, first, second = make_library()
    test_op = TestOperator(filepath, CatalogRemoveEmptyOperatorProperties)
    bpy.ops.wm.open_mainfile(filepath=str(library / "first.blend"))
    CatalogsHelper().ensure_or_create_catalog_definition("empty")

    test_op.op_props.run_in_file()

    assert {catalog[0] for catalog in all_catalogs()} == {first, second}


def test_removing_empty_catalogs_removes_nothing_if_a_file_cannot_be_read(filepath):
    library, _, _ = make_library()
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
