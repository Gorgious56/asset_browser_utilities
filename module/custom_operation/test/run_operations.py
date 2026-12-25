# Regression guard for: without "Operate in Batches", custom operations failed
# Structural cause: fixed at module/custom_operation/operator/operation_custom.py::OperationCustomOperatorProperties
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.custom_operation.operator.operation_custom import OperationCustomOperatorProperties


def test_every_asset_gets_every_operation_in_both_modes(filepath):
    for operate_in_batches in (True, False):
        op_props = TestOperator(filepath, OperationCustomOperatorProperties, filter_assets=True).op_props
        op_props.ensure_operations_amount()
        op_props.operate_in_batches = operate_in_batches
        op_props.shown_ops = 2
        for setting, mode, value in zip(op_props.operations, ("Prefix", "Suffix"), ("new_", "_old")):
            setting.type = "RENAME_ASSET"
            setting.enum_value = mode
            setting.string_value = value
        names = sorted(asset.name for asset in op_props.get_assets())

        op_props.run_in_file()
        op_props.run_in_file()

        assert len(names) > 1
        assert sorted(a.name for a in op_props.get_assets()) == sorted(f"new_new_{n}_old_old" for n in names)


def test_a_material_shared_by_two_assets_is_renamed_once_without_batches(filepath):
    op_props = TestOperator(filepath, OperationCustomOperatorProperties, filter_assets=True).op_props
    shared = bpy.data.materials.new("Shared")
    for asset in [o for o in op_props.get_assets() if isinstance(o, bpy.types.Object) and o.type == "MESH"]:
        asset.data.materials.clear()
        asset.data.materials.append(shared)
    cube = bpy.data.objects.new("Second user", bpy.data.meshes.new("Second user"))
    cube.data.materials.append(shared)
    cube.asset_mark()
    op_props.ensure_operations_amount()
    op_props.operate_in_batches = False
    setting = op_props.operations[0]
    setting.type, setting.enum_value, setting.string_value = "RENAME_MATERIAL", "Prefix", "Old_"

    op_props.run_in_file()

    assert shared.name == "Old_Shared"
