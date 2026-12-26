# Regression guard for: tags hidden by the - button were still applied, and Add Tags had no text field after Remove
# Tags with "Remove All"
# Structural cause: fixed at module/tag/tool.py::TagAddOrRemoveOperatorProperties and TagCollection.removes_all
import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.tag.tool import TagAddOrRemoveOperatorProperties


def _prepare(filepath, add):
    op_props = TestOperator(filepath, TagAddOrRemoveOperatorProperties, filter_assets=True).op_props
    op_props.init(add=add)
    return op_props


def _material_asset(*tags):
    material = bpy.data.materials.new("Tagged")
    material.asset_mark()
    for tag in tags:
        material.asset_data.tags.new(tag)
    return material


def _type_tags_then_show_only_one(op_props):
    tags = op_props.tag_collection
    for _ in range(2):
        tags.tag_internal = "+"
    for item, name in zip(tags.items, ("first", "second", "third")):
        item.name = name
    for _ in range(2):
        tags.tag_internal = "-"


def test_a_hidden_tag_is_not_added(filepath):
    op_props = _prepare(filepath, add=True)
    _type_tags_then_show_only_one(op_props)
    material = _material_asset()

    op_props.run_on_asset(material)

    assert [tag.name for tag in material.asset_data.tags] == ["first"]


def test_a_hidden_tag_is_not_removed(filepath):
    op_props = _prepare(filepath, add=False)
    _type_tags_then_show_only_one(op_props)
    material = _material_asset("first", "second", "third")

    op_props.run_on_asset(material)

    assert [tag.name for tag in material.asset_data.tags] == ["second", "third"]


def test_remove_all_is_ignored_when_adding(filepath):
    op_props = _prepare(filepath, add=False)
    op_props.tag_collection.remove_all = True
    op_props.init(add=True)

    assert not op_props.tag_collection.removes_all
