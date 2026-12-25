# Regression guard for: Merge with a chosen base material merged another one in external files
# Structural cause: fixed at module/material/operator/merge.py::MaterialMergeOperatorProperties
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.material.operator.merge import MaterialMergeOperatorProperties


def _add_material_with_duplicate(name):
    material = bpy.data.materials.new(name)
    duplicate = material.copy()
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(duplicate)
    bpy.data.objects.new(name, mesh)


def _material_of(object_name):
    return bpy.data.objects[object_name].data.materials[0].name


def test_merging_a_chosen_material_in_a_file_with_other_materials(filepath):
    test_op = TestOperator(filepath, MaterialMergeOperatorProperties)
    _add_material_with_duplicate("Wood")
    test_op.op_props.execute_all = False
    test_op.op_props.material_name = "Wood"
    # The choice is read back in another file, which holds other materials
    _add_material_with_duplicate("Steel")

    test_op.execute()

    assert (_material_of("Wood"), _material_of("Steel")) == ("Wood", "Steel.001")


def test_merging_a_material_missing_from_the_file_changes_nothing(filepath):
    test_op = TestOperator(filepath, MaterialMergeOperatorProperties)
    _add_material_with_duplicate("Steel")
    test_op.op_props.execute_all = False
    test_op.op_props.material_name = "Wood"

    assert test_op.execute() is False
    assert _material_of("Steel") == "Steel.001"
