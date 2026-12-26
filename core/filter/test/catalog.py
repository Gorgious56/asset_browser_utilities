# Regression guard for: Filter By Catalog matched nothing when the catalog that the list already showed was kept
# Structural cause: fixed at core/filter/catalog.py::FilterCatalog.keep_choice
import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.author.set import AuthorSetOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def test_the_catalog_shown_is_the_one_that_filters(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True).op_props.author = "Zoé"
    filters = get_from_cache(AssetFilterSettings)
    filters.filter_catalog.from_current_file = False
    filters.filter_catalog.property_unset("catalog_from_definition")
    filters.filter_catalog.catalog_uuid = ""
    filters.filter_catalog.active = True
    shown = CatalogsHelper.get_catalogs()[0][0]
    material = bpy.data.materials.new("In the catalog shown")
    material.asset_mark()
    material.asset_data.catalog_id = shown

    bpy.ops.abu.author_set("EXEC_DEFAULT")

    assert material.asset_data.author == "Zoé"


def test_a_catalog_that_the_library_does_not_have_is_not_replaced_by_another(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True)
    filter_catalog = get_from_cache(AssetFilterSettings).filter_catalog
    filter_catalog.catalog_uuid = "catalog of another library"

    filter_catalog.keep_choice()

    assert filter_catalog.catalog_uuid == "catalog of another library"
