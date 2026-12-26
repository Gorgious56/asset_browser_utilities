# Regression guard for: Merge said nothing in the interface when the name was empty or not in the file
# Structural cause: fixed at core/operator/tool.py::BatchFolderOperator.get_refusal
import bpy

from asset_browser_utilities.core.test.dialog import assert_refused
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.material.operator.merge import MaterialMergeOperatorProperties
from asset_browser_utilities.module.node_tree.operator.merge import NodeTreeMergeOperatorProperties


def test_merging_materials_says_what_is_missing(filepath):
    op_props = TestOperator(filepath, MaterialMergeOperatorProperties).op_props
    op_props.execute_all = False
    op_props.material_name = ""
    assert_refused(bpy.ops.abu.material_merge, "Choose a base material first")

    op_props.material_name = "Nowhere"
    assert_refused(bpy.ops.abu.material_merge, "No material named 'Nowhere' in this file")


def test_merging_node_trees_says_what_is_missing(filepath):
    op_props = TestOperator(filepath, NodeTreeMergeOperatorProperties).op_props
    op_props.execute_all = False
    op_props.node_tree_name = ""
    assert_refused(bpy.ops.abu.node_tree_merge, "Choose a base node tree first")

    op_props.node_tree_name = "Nowhere"
    assert_refused(bpy.ops.abu.node_tree_merge, "No node tree named 'Nowhere' in this file")
