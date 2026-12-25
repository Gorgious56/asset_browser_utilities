"""Settings of a run, written to a file for the processes that handle the external files.

They do not go through the user preferences on disk: saving those would also save every unrelated change the user has
not saved yet, and the files that start late would read whatever they contain at that moment.
"""

import json
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_cache, get_current_operator_attribute
from asset_browser_utilities.core.preferences.tool import get_preferences
from asset_browser_utilities.core.tool import fill_property_group, property_group_to_dict

PREFERENCES = ("save_compress", "verbose")
# In this order: the list of catalogs depends on the library, and the list of operations on the asset filters
SHARED_SETTINGS = (
    "library_settings",
    "catalog_settings",
    "asset_filter_settings",
    "selected_assets",
    "op_current",
)


def save_run_settings(filepath):
    cache = get_cache()
    cache_settings = {
        name: property_group_to_dict(getattr(cache, name))
        for name in (*SHARED_SETTINGS, get_current_operator_attribute())
    }
    # The filter only reads catalog_uuid. The list it was chosen from may not exist in the process: Export starts on a
    # file that is not in the library
    cache_settings["asset_filter_settings"]["filter_catalog"].pop("catalog_from_definition", None)
    settings = {
        "preferences": {name: getattr(get_preferences(), name) for name in PREFERENCES},
        "asset_libraries": [(library.name, library.path) for library in _get_asset_libraries()],
        "cache": cache_settings,
    }
    Path(filepath).write_text(json.dumps(settings), encoding="utf-8")


def load_run_settings(filepath):
    """Replace the settings of this Blender, in memory only."""
    settings = json.loads(Path(filepath).read_text(encoding="utf-8"))
    for name, value in settings["preferences"].items():
        setattr(get_preferences(), name, value)
    _replace_asset_libraries(settings["asset_libraries"])
    cache = get_cache()
    for name, values in settings["cache"].items():
        cache.property_unset(name)
        fill_property_group(getattr(cache, name), values)


def _get_asset_libraries():
    return bpy.context.preferences.filepaths.asset_libraries


def _replace_asset_libraries(names_and_paths):
    asset_libraries = _get_asset_libraries()
    for library in reversed(asset_libraries[:]):
        asset_libraries.remove(library)
    for name, path in names_and_paths:
        asset_libraries.new(name=name, directory=path)
