import bpy

from asset_browser_utilities.core.filter.type import get_object_types, get_types
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.operator.mark import AssetMarkOperatorProperties
from asset_browser_utilities.module.asset.test.tool import all_ids


def mark_and_get_new_assets(filepath, **filters):
    test_op = TestOperator(filepath, AssetMarkOperatorProperties, **filters)
    assets_before = {_id for _id in all_ids() if _id.asset_data}
    test_op.op_props.generate_previews = False
    test_op.execute()
    return {_id for _id in all_ids() if _id.asset_data} - assets_before, assets_before


def test_marking_all_assets_in_current_file(filepath):
    new_assets, assets_before = mark_and_get_new_assets(filepath)

    supported_ids = {_id for a_t in get_types() for _id in getattr(bpy.data, a_t[0])}
    assert new_assets == supported_ids - assets_before


def test_marking_different_asset_types_in_current_file(filepath):
    for asset_type, *_ in get_types():
        new_assets, assets_before = mark_and_get_new_assets(filepath, filter_types={asset_type})

        assert new_assets == set(getattr(bpy.data, asset_type)) - assets_before, asset_type


def test_marking_different_object_types_in_current_file(filepath):
    for object_type, *_ in get_object_types():
        new_assets, assets_before = mark_and_get_new_assets(
            filepath, filter_types={"objects"}, filter_object_types={object_type}
        )

        expected = {obj for obj in bpy.data.objects if obj.type == object_type}
        assert new_assets == expected - assets_before, object_type
