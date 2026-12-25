from asset_browser_utilities.core.library.reader import assets_of_blend_file
from asset_browser_utilities.core.library.tool import iterate_blend_files_following_links
from asset_browser_utilities.module.asset.tool import all_assets


def get_catalog_ids_used_under(folder):
    """Catalogs used by the current file and by every .blend file of a folder and its subfolders."""
    used_ids = {asset_data.catalog_id for asset_data in all_assets()}
    for blend_file in iterate_blend_files_following_links(folder):
        with assets_of_blend_file(blend_file) as assets:
            used_ids.update(asset.asset_data.catalog_id for _, asset in assets)
    return used_ids
