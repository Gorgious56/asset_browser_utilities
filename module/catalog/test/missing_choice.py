# Regression guard for: a catalog list left blank must not become its first catalog in the processes of a batch
# Structural cause: fixed at core/operator/tool.py::BatchFolderOperator.get_missing_choice
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.move_from_a_to_b import CatalogMoveFromAToBOperatorProperties
from asset_browser_utilities.module.catalog.operator.move_to import CatalogMoveOperatorProperties
from asset_browser_utilities.module.catalog.operator.remove_from import CatalogRemoveFromOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def _choose_a_catalog_then_remove_it(catalogs):
    helper = CatalogsHelper()
    uuid = helper.ensure_or_create_catalog_definition("last of the list")
    for catalog in catalogs:
        catalog.catalog = uuid
    helper.remove_catalog_by_uuid(uuid)


def _assert_a_catalog_is_asked_for(operator):
    try:
        operator("EXEC_DEFAULT")
    except RuntimeError as error:  # How Blender passes an error report to a script
        assert "Choose" in str(error), error
    else:
        raise AssertionError("The operator ran with a blank catalog")


def test_the_operators_that_need_a_catalog_refuse_a_blank_one(filepath):
    op_props = TestOperator(filepath, CatalogMoveOperatorProperties, filter_assets=True).op_props
    op_props.mode = "Existing"
    _choose_a_catalog_then_remove_it([op_props.catalog])
    _assert_a_catalog_is_asked_for(bpy.ops.abu.catalog_move)

    op_props = TestOperator(filepath, CatalogRemoveFromOperatorProperties, filter_assets=True).op_props
    op_props.filter = True
    _choose_a_catalog_then_remove_it([op_props.catalog])
    _assert_a_catalog_is_asked_for(bpy.ops.abu.catalog_remove_from)

    op_props = TestOperator(filepath, CatalogMoveFromAToBOperatorProperties, filter_assets=True).op_props
    _choose_a_catalog_then_remove_it([op_props.catalog_from, op_props.catalog_to])
    _assert_a_catalog_is_asked_for(bpy.ops.abu.catalog_move_from_a_to_b)


def test_a_blank_catalog_does_not_matter_when_it_is_not_used(filepath):
    op_props = TestOperator(filepath, CatalogMoveOperatorProperties, filter_assets=True).op_props
    _choose_a_catalog_then_remove_it([op_props.catalog])
    op_props.mode = "New"
    op_props.catalog_name = "New"

    assert bpy.ops.abu.catalog_move("EXEC_DEFAULT") == {"FINISHED"}
