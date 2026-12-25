from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.operator.unmark import AssetUnmarkOperatorProperties
from asset_browser_utilities.module.asset.test.tool import all_ids, assert_that_id_is_not_an_asset


def test_unmarking_all_assets_in_current_file(filepath):
    test_op = TestOperator(filepath, AssetUnmarkOperatorProperties, filter_assets=True)
    assert any(_id.asset_data for _id in all_ids())

    test_op.execute()

    for _id in all_ids():
        assert_that_id_is_not_an_asset(_id)
