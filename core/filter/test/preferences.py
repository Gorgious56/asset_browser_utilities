# Regression guard for: the preferences offered no way to store asset filters in a preset
# Structural cause: fixed at core/cache/prop.py::Cache.draw and core/filter/main.py::prepare_for_preferences
from asset_browser_utilities.core.preferences.tool import get_preferences


def test_a_new_preset_has_a_field_to_type_a_tag_and_offers_a_catalog(filepath):
    preset = get_preferences().presets.add()
    try:
        filters = preset.asset_filter_settings

        filters.prepare_for_preferences(with_catalog=True)

        assert len(filters.filter_tag.tags.items) > 0
        assert filters.filter_catalog.allow and filters.filter_selection.allow
    finally:
        get_preferences().presets.clear()
