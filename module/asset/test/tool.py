import bpy

from asset_browser_utilities.module.asset.tool import is_asset


def all_ids():
    return set(bpy.data.user_map())


def assert_that_id_is_not_an_asset(_id):
    assert not is_asset(_id), f"'{repr(_id)}' should NOT be an asset."
