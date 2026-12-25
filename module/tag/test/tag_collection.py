from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.tag.tool import TagAddOrRemoveOperatorProperties


def test_plus_and_minus_buttons_change_the_number_of_tags(filepath):
    op_props = TestOperator(filepath, TagAddOrRemoveOperatorProperties).op_props
    op_props.init()
    tags = op_props.tag_collection
    before = tags.shown_tags

    tags.tag_internal = "+"
    assert tags.shown_tags == before + 1
    tags.tag_internal = "-"
    assert tags.shown_tags == before
