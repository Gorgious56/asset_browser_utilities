# Regression guard for: the preferences offered no way to store asset filters in a preset
# Structural cause: fixed at core/cache/prop.py::Cache.draw and core/filter/main.py::prepare_for_preferences
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import CatalogExportSettings
from asset_browser_utilities.core.preferences.tool import get_preferences
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def test_a_new_preset_has_a_field_to_type_a_tag_and_offers_a_catalog(filepath):
    preset = get_preferences().presets.add()
    try:
        filters = preset.asset_filter_settings

        filters.prepare_for_preferences(with_catalog=True)

        assert len(filters.filter_tag.tags.items) > 0
        assert filters.filter_catalog.allow and filters.filter_selection.allow
    finally:
        get_preferences().presets.clear()


def test_a_preset_remembers_the_catalog_its_list_shows(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    uuid = CatalogsHelper(folder / CatalogsHelper.CATALOGS_FILENAME).ensure_or_create_catalog_definition("chairs")
    get_from_cache(CatalogExportSettings).path = str(folder)
    preset = get_preferences().presets.add()
    try:
        filters = preset.asset_filter_settings
        filters.filter_catalog.active = True

        filters.prepare_for_preferences(with_catalog=True)

        assert filters.filter_catalog.catalog_uuid == uuid
    finally:
        get_preferences().presets.clear()
