# Regression guard for: a preset silently kept the tag, author, license and copyright filters of the run before, and
# the defaults of an operator went to the operator used before it
# Structural cause: fixed at core/tool.py::copy_property_group and core/operator/tool.py::update_preset
from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.preferences.tool import get_preferences
from asset_browser_utilities.core.test.dialog import open_dialog
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.core.tool import property_group_to_dict
from asset_browser_utilities.module.asset.export.operator import ABU_OT_asset_export, AssetExportOperatorProperties
from asset_browser_utilities.module.author.set import ABU_OT_author_set, AuthorSetOperatorProperties
from asset_browser_utilities.module.tag.operator.add import ABU_OT_tag_add
from asset_browser_utilities.module.tag.tool import TagAddOrRemoveOperatorProperties

FILTERS = ("filter_tag", "filter_author", "filter_license", "filter_copyright", "filter_name", "filter_types")


def _new_preset(name):
    preset = get_preferences().presets.add()
    preset.name = name
    return preset


def test_every_filter_of_a_preset_reaches_the_dialog(filepath):
    TestOperator(filepath, TagAddOrRemoveOperatorProperties)
    preset = _new_preset("Every filter")
    filters = preset.asset_filter_settings
    for name in ("filter_tag", "filter_author", "filter_license", "filter_copyright", "filter_name"):
        getattr(filters, name).active = True
    filters.filter_tag.orand = "OR"
    filters.filter_tag.tags.items.add().name = "chair"
    filters.filter_author.name = "Zoé"
    filters.filter_license.name = "CC0"
    filters.filter_copyright.name = "Studio"
    filters.filter_name.value = "Wood"
    filters.filter_types.types = {"materials"}

    try:
        open_dialog(ABU_OT_tag_add, get_from_cache(TagAddOrRemoveOperatorProperties), preset="Every filter")

        applied = get_from_cache(AssetFilterSettings)
        for name in ("filter_author", "filter_license", "filter_copyright", "filter_name"):
            assert getattr(applied, name).active
        assert applied.filter_author.name == "Zoé"
        assert applied.filter_license.name == "CC0"
        assert applied.filter_copyright.name == "Studio"
        assert applied.filter_name.value == "Wood"
        assert set(applied.filter_types.types) == {"materials"}
        assert (applied.filter_tag.active, applied.filter_tag.orand) == (True, "OR")
        assert applied.filter_tag.tags.get_valid_tags() == ["chair"]
    finally:
        get_preferences().presets.clear()


def test_the_default_preset_clears_the_filters_of_the_run_before(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties)
    applied = get_from_cache(AssetFilterSettings)
    applied.filter_author.active = True
    applied.filter_author.name = "Zoé"

    open_dialog(ABU_OT_author_set, get_from_cache(AuthorSetOperatorProperties))

    assert property_group_to_dict(get_from_cache(AssetFilterSettings).filter_author) == {}


def test_the_defaults_go_to_the_operator_that_is_being_opened(filepath):
    TestOperator(filepath, TagAddOrRemoveOperatorProperties)  # The operator used before
    defaults = get_preferences().defaults.get(AuthorSetOperatorProperties)
    defaults.author = "Default author"

    try:
        open_dialog(ABU_OT_author_set, get_from_cache(AuthorSetOperatorProperties))

        assert get_from_cache(AuthorSetOperatorProperties).author == "Default author"
    finally:
        defaults.property_unset("author")


def test_a_preset_leaves_the_state_of_a_run_alone(filepath):
    TestOperator(filepath, AssetExportOperatorProperties)
    op_props = get_from_cache(AssetExportOperatorProperties)
    op_props.file_exports.clear()
    op_props.file_exports.add().filepath = "running.blend"

    open_dialog(ABU_OT_asset_export, op_props)

    assert [export.filepath for export in op_props.file_exports] == ["running.blend"]


def test_what_was_typed_in_the_dialog_is_still_there_the_next_time(filepath):
    TestOperator(filepath, TagAddOrRemoveOperatorProperties)
    op_props = get_from_cache(TagAddOrRemoveOperatorProperties)
    op_props.init(add=True)
    op_props.tag_collection.items[0].name = "chair"

    open_dialog(ABU_OT_tag_add, op_props)

    assert op_props.tags == ["chair"]
