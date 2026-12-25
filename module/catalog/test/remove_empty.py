from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.tool import all_assets
from asset_browser_utilities.module.catalog.operator.remove_empty import CatalogRemoveEmptyOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper, all_catalogs


def test_removing_all_empty_catalogs(filepath):
    test_op = TestOperator(filepath, CatalogRemoveEmptyOperatorProperties)
    used_catalogs = {catalog[0] for catalog in all_catalogs()} & {asset.catalog_id for asset in all_assets()}
    empty_catalog = CatalogsHelper().ensure_or_create_catalog_definition("empty")

    test_op.execute()

    remaining_catalogs = {catalog[0] for catalog in all_catalogs()}
    assert empty_catalog not in remaining_catalogs
    assert remaining_catalogs == used_catalogs
