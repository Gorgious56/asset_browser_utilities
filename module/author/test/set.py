from ....core.test.prop import TestOperator
from ..set import AuthorSetOperatorProperties

from ...asset.tool import all_assets


def test_setting_author_on_all_assets(filepath):
    test_op = TestOperator(
        filepath=filepath,
        op_props_class=AuthorSetOperatorProperties,
        filter_assets=True,
    )

    for author in ("test_author", ""):
        test_op.op_props.author = author
        test_op.execute()

        for asset in all_assets():
            assert (
                asset.author == author
            ), f"{repr(asset)}'s author should be '{author}' instead of '{asset.author}'"
