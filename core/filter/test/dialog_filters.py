# Regression guard for: Import, Merge and Replace showed filters that did nothing
# Structural cause: fixed at core/operator/tool.py::BatchFolderOperator._invoke_without_asset_filters
from ...cache.tool import get_from_cache
from ..main import AssetFilterSettings
from ...library.prop import LibraryType
from ...test.dialog import open_dialog
from ...test.prop import TestOperator
from ....module.asset.import_.operator import ABU_OT_asset_mark, AssetImportOperatorProperties
from ....module.material.operator.merge import ABU_OT_material_merge, MaterialMergeOperatorProperties


def test_merge_offers_no_filter_on_the_current_file(filepath):
    TestOperator(filepath, MaterialMergeOperatorProperties)

    open_dialog(ABU_OT_material_merge, get_from_cache(MaterialMergeOperatorProperties))

    filters = get_from_cache(AssetFilterSettings)
    assert not (filters.filter_types.allow or filters.filter_name.allow or filters.filter_selection.allow)
    assert not filters.filter_assets.only_assets


def test_import_only_offers_the_filters_it_applies(filepath):
    TestOperator(filepath, AssetImportOperatorProperties)

    open_dialog(ABU_OT_asset_mark, get_from_cache(AssetImportOperatorProperties))

    filters = get_from_cache(AssetFilterSettings)
    assert filters.filter_name.allow
    assert not filters.filter_types.allow


def test_the_selection_is_offered_according_to_the_source_being_opened(filepath):
    TestOperator(filepath, MaterialMergeOperatorProperties)  # The source used before is the current file

    open_dialog(
        ABU_OT_material_merge,
        get_from_cache(MaterialMergeOperatorProperties),
        source=LibraryType.FileExternal.value,
    )

    assert get_from_cache(AssetFilterSettings).filter_selection.allow
