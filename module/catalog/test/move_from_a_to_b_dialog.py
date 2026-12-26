# Regression guard for: Move From A to B stopped with an error as soon as a file held something that is not an asset
# Structural cause: fixed at module/catalog/operator/move_from_a_to_b.py::ABU_OT_catalog_move_from_a_to_b.invoke
import bpy

from asset_browser_utilities.core.test.dialog import open_dialog
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.move_from_a_to_b import (
    ABU_OT_catalog_move_from_a_to_b,
    CatalogMoveFromAToBOperatorProperties,
)
from asset_browser_utilities.module.catalog.test.tool import CATALOG_FROM_UUID, CATALOG_TO_UUID


def test_data_that_is_not_an_asset_is_ignored(filepath):
    op_props = TestOperator(filepath, CatalogMoveFromAToBOperatorProperties).op_props
    bpy.data.materials.new("Not an asset")
    open_dialog(ABU_OT_catalog_move_from_a_to_b, op_props)
    op_props.catalog_from.catalog = CATALOG_FROM_UUID
    op_props.catalog_to.catalog = CATALOG_TO_UUID

    op_props.run_in_file()
