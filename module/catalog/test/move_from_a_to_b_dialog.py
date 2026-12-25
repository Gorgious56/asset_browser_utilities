# Regression guard for: Move From A to B stopped with an error as soon as a file held something that is not an asset
# Structural cause: fixed at module/catalog/operator/move_from_a_to_b.py::ABU_OT_catalog_move_from_a_to_b.invoke
from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.operator.tool import BatchFolderOperator
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.move_from_a_to_b import (
    ABU_OT_catalog_move_from_a_to_b,
    CatalogMoveFromAToBOperatorProperties,
)
from asset_browser_utilities.module.catalog.test.tool import CATALOG_FROM_UUID, CATALOG_TO_UUID


def _open_dialog(op_props):
    """Open the dialog as the menu does. Blender only calls "invoke" with a window: this stands in for it."""
    dialog = BatchFolderOperator()
    dialog.source, dialog.preset, dialog.operator_settings = "", "ABU_DEFAULT", op_props
    window_manager = SimpleNamespace(invoke_props_dialog=lambda operator: {"RUNNING_MODAL"})
    context = SimpleNamespace(selected_assets=[], asset=None, window_manager=window_manager)
    ABU_OT_catalog_move_from_a_to_b.invoke(dialog, context, None)


def test_data_that_is_not_an_asset_is_ignored(filepath):
    op_props = TestOperator(filepath, CatalogMoveFromAToBOperatorProperties).op_props
    bpy.data.materials.new("Not an asset")
    _open_dialog(op_props)
    op_props.catalog_from.catalog = CATALOG_FROM_UUID
    op_props.catalog_to.catalog = CATALOG_TO_UUID

    op_props.run_in_file()
