from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.filter.container import get_all_assets_in_file
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.operator.copy import AssetDataCopyOperatorProperties
from asset_browser_utilities.module.asset.tool import get_selected_assets_cache


def assert_that_two_assets_data_share_the_same_property(a, b, prop_name):
    assert getattr(a, prop_name) == getattr(
        b, prop_name
    ), f"{repr(a.id_data)}'s {prop_name} should be the same as {repr(b.id_data)}"


def assert_that_two_assets_data_share_the_same_catalog(a, b):
    assert_that_two_assets_data_share_the_same_property(a, b, "catalog_id")


def assert_that_two_assets_data_share_the_same_description(a, b):
    assert_that_two_assets_data_share_the_same_property(a, b, "description")


def assert_that_two_assets_data_share_the_same_author(a, b):
    assert_that_two_assets_data_share_the_same_property(a, b, "author")


def assert_that_two_assets_data_share_the_same_preview(a, b):
    assert list(a.id_data.preview.image_size) == list(
        b.id_data.preview.image_size
    ), f"{repr(a.id_data)} and {b.id_data} should have the same preview size"
    for pxl_a, pxl_b in zip(a.id_data.preview.image_pixels, b.id_data.preview.image_pixels):
        assert pxl_a == pxl_b, f"{repr(a.id_data)} and {b.id_data} should have the same preview pixels"


def assert_that_a_has_at_as_least_the_same_tags_as_b(a, b):
    tags_to = [tag.name for tag in a.tags]
    for tag in b.tags:
        assert tag.name in tags_to, f"{repr(a.id_data)} should have the same tags as {b.id_data}"


def test_copying_all_props_from_active_to_selected_in_current_file(filepath):
    test_op = TestOperator(filepath, AssetDataCopyOperatorProperties, filter_assets=True)
    for prop_name in ("tags", "preview", "catalog", "author", "description"):
        setattr(test_op.op_props, prop_name, True)

    asset_from = bpy.data.objects["asset_copy_from"]
    asset_from.preview.image_size = (2, 2)
    asset_from.preview.image_pixels = [1, 2, 3, 4]
    # bpy.types.AssetRepresentation can't be created from Python
    active_asset = SimpleNamespace(
        full_library_path="", full_path="", id_type="OBJECT", name=asset_from.name, local_id=asset_from
    )
    selected_assets = get_selected_assets_cache()
    selected_assets.init()
    selected_assets.add_asset(active_asset)
    selected_assets.set_active(active_asset)

    test_op.execute()

    asset_from = bpy.data.objects["asset_copy_from"]
    targets = [asset for asset in get_all_assets_in_file() if asset != asset_from]
    assert targets
    for asset_to in targets:
        data_to, data_from = asset_to.asset_data, asset_from.asset_data
        assert_that_two_assets_data_share_the_same_catalog(data_to, data_from)
        assert_that_two_assets_data_share_the_same_description(data_to, data_from)
        assert_that_two_assets_data_share_the_same_author(data_to, data_from)
        assert_that_two_assets_data_share_the_same_preview(data_to, data_from)
        assert_that_a_has_at_as_least_the_same_tags_as_b(data_to, data_from)
