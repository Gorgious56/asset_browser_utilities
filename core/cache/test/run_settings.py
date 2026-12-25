# Regression guard for: the settings of a run went through the user preferences saved on disk
# Structural cause: fixed at core/cache/run_settings.py
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.run_settings import load_run_settings, save_run_settings
from asset_browser_utilities.core.cache.tool import get_current_operator_properties, get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.library.prop import LibraryExportSettings
from asset_browser_utilities.core.operator.prop import CurrentOperatorProperty
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.author.set import AuthorSetOperatorProperties
from asset_browser_utilities.module.catalog.test.tool import CATALOG_TO_UUID
from asset_browser_utilities.module.custom_operation.operator.operation_custom import OperationCustomOperatorProperties


def _replace_libraries(names_and_paths):
    libraries = bpy.context.preferences.filepaths.asset_libraries
    for library in reversed(libraries[:]):
        libraries.remove(library)
    for name, path in names_and_paths:
        libraries.new(name=name, directory=str(path))


def _fill_operations(op_props, vectors):
    op_props.operations.clear()
    for vector in vectors:
        operation = op_props.operations.add()
        operation.type = "TRANSLATE"
        operation.vector_value = vector


def test_the_settings_of_a_run_replace_the_ones_of_the_process(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    op_props = TestOperator(filepath, OperationCustomOperatorProperties, filter_types={"objects", "materials"}).op_props
    library_settings, filters = get_from_cache(LibraryExportSettings), get_from_cache(AssetFilterSettings)
    _replace_libraries([("First", folder / "first"), ("Rémi", folder / "Rémi")])
    library_settings.library_user_path = str(folder / "Rémi")
    library_settings.files = ["a.blend", "é.blend"]
    filters.filter_name.property_unset("value")
    _fill_operations(op_props, [(1, 2, 3), (4, 5, 6)])
    save_run_settings(folder / "settings.json")

    # What the preferences of the process may hold
    _replace_libraries([("Other", folder / "other")])
    library_settings.files = []
    filters.filter_name.value = "left by an earlier run"
    _fill_operations(op_props, [(7, 8, 9)])
    filters.filter_types.types = {"worlds"}
    get_from_cache(CurrentOperatorProperty).class_name = str(AuthorSetOperatorProperties)
    load_run_settings(folder / "settings.json")

    library_settings, filters = get_from_cache(LibraryExportSettings), get_from_cache(AssetFilterSettings)
    op_props = get_current_operator_properties()
    assert [(o.type, tuple(o.vector_value)) for o in op_props.operations] == [
        ("TRANSLATE", (1, 2, 3)),
        ("TRANSLATE", (4, 5, 6)),
    ]
    assert Path(library_settings.library_user_path) == folder / "Rémi"
    assert library_settings.files == ["a.blend", "é.blend"]
    assert filters.filter_types.types == {"objects", "materials"}
    assert filters.filter_name.value == ""


def test_a_catalog_filter_reaches_a_process_that_starts_on_another_file(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True)
    get_from_cache(AssetFilterSettings).filter_catalog.catalog = CATALOG_TO_UUID
    settings = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "settings.json"
    save_run_settings(settings)

    bpy.ops.wm.read_homefile(use_empty=True)  # Export does so: no catalog can be listed from there
    load_run_settings(settings)

    assert get_from_cache(AssetFilterSettings).filter_catalog.catalog_uuid == CATALOG_TO_UUID
