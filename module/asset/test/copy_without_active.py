# Regression guard for: Copy From Active failed without an active asset, and on the first asset made active
# Structural cause: fixed at module/asset/operator/copy.py and module/asset/prop.py::SelectedAssetRepresentations
from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.test.dialog import assert_refused
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.operator.copy import AssetDataCopyOperatorProperties
from asset_browser_utilities.module.asset.tool import get_selected_assets_cache


def test_copying_without_an_active_asset_is_refused(filepath):
    TestOperator(filepath, AssetDataCopyOperatorProperties, filter_assets=True)
    get_selected_assets_cache().init()

    assert_refused(bpy.ops.abu.asset_data_copy, "Select an active asset first")


def test_an_active_asset_that_is_not_selected_is_found(filepath):
    TestOperator(filepath, AssetDataCopyOperatorProperties)
    selected_assets = get_selected_assets_cache()
    selected_assets.init()
    active = SimpleNamespace(full_library_path="", full_path="", id_type="OBJECT", name="Chair", local_id=None)

    selected_assets.set_active(active)

    assert selected_assets.active_asset.name == "Chair"
