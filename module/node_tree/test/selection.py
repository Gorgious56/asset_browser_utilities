# Regression guard for: Replace and Merge Node Trees changed other node groups in external files
# Structural cause: fixed at module/node_tree/operator/replace.py::NodeTreeReplaceOperatorProperties
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.node_tree.operator.merge import NodeTreeMergeOperatorProperties
from asset_browser_utilities.module.node_tree.operator.replace import NodeTreeReplaceOperatorProperties


def _add_group(name):
    return bpy.data.node_groups.new(name, "GeometryNodeTree")


def _add_user_of(group):
    user = bpy.data.objects.new(f"user of {group.name}", bpy.data.meshes.new(group.name))
    user.modifiers.new("nodes", "NODES").node_group = group
    return user.name


def _group_of(object_name):
    return bpy.data.objects[object_name].modifiers[0].node_group.name


def test_replacing_chosen_node_groups_in_a_file_with_other_node_groups(filepath):
    test_op = TestOperator(filepath, NodeTreeReplaceOperatorProperties)
    old_user = _add_user_of(_add_group("Old"))
    _add_group("New")
    test_op.op_props.tree_type = "GEOMETRY"
    test_op.op_props.node_tree_old = "Old"
    test_op.op_props.node_tree_new = "New"
    # The choices are read back in another file, which holds other node groups
    other_user = _add_user_of(_add_group("Aaa"))

    test_op.execute()

    assert (_group_of(old_user), _group_of(other_user)) == ("New", "Aaa")


def test_replacing_a_node_group_missing_from_the_file_changes_nothing(filepath):
    test_op = TestOperator(filepath, NodeTreeReplaceOperatorProperties)
    user = _add_user_of(_add_group("Aaa"))
    test_op.op_props.tree_type = "GEOMETRY"
    test_op.op_props.node_tree_old = "Aaa"
    test_op.op_props.node_tree_new = "New"

    assert test_op.execute() is False
    assert _group_of(user) == "Aaa"


def test_merging_a_chosen_node_group_in_a_file_with_other_node_groups(filepath):
    test_op = TestOperator(filepath, NodeTreeMergeOperatorProperties)
    wood = _add_group("Wood")
    wood_user = _add_user_of(wood.copy())
    test_op.op_props.tree_type = "GEOMETRY"
    test_op.op_props.execute_all = False
    test_op.op_props.node_tree_name = "Wood"
    steel = _add_group("Aaa")
    steel_user = _add_user_of(steel.copy())

    test_op.execute()

    assert (_group_of(wood_user), _group_of(steel_user)) == ("Wood", "Aaa.001")
