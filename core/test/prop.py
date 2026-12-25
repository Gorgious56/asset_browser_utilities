import shutil
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.prop import CurrentOperatorProperty


class TestOperator:
    """Run the logic of an operator on a temporary copy of a blend file and of the files next to it."""

    def __init__(
        self,
        filepath,
        op_props_class,
        filter_assets=False,
        filter_types=False,
        filter_object_types=False,
    ):
        folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "files"
        shutil.copytree(Path(filepath).parent, folder)
        bpy.ops.wm.open_mainfile(filepath=str(folder / Path(filepath).name))

        library_settings = get_from_cache(LibraryExportSettings)
        library_settings.source = LibraryType.FileCurrent.value
        library_settings.folder = str(folder)

        get_from_cache(CurrentOperatorProperty).class_name = str(op_props_class)
        self.op_props = get_from_cache(op_props_class)

        filters = get_from_cache(AssetFilterSettings)
        filters.filter_assets.only_assets = filter_assets
        filters.filter_types.types_global_filter = bool(filter_types)
        if filter_types:
            filters.filter_types.types = filter_types
        filters.filter_types.types_object_filter = bool(filter_object_types)
        if filter_object_types:
            filters.filter_types.types_object = filter_object_types
        for other_filter in (
            filters.filter_selection,
            filters.filter_name,
            filters.filter_catalog,
            filters.filter_tag,
            filters.filter_author,
            filters.filter_license,
            filters.filter_copyright,
        ):
            other_filter.active = False

    def execute(self):
        return self.op_props.run_in_file()
