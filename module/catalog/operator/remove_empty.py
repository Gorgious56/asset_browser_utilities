import os
from pathlib import Path

import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty

from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps
from asset_browser_utilities.core.cache.tool import get_current_operator_properties, get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.reader import assets_of_blend_file
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.module.asset.tool import all_assets
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def iterate_blend_files_under(folder):
    """Every .blend file of a folder and its subfolders, symbolic links included."""
    visited = set()
    for root, folders, files in os.walk(folder, followlinks=True):
        real_root = os.path.realpath(root)
        if real_root in visited:  # A link that loops back
            folders.clear()
            continue
        visited.add(real_root)
        yield from (Path(root) / name for name in files if name.lower().endswith(".blend"))


def get_catalog_ids_used_under(folder):
    """Catalogs used by the current file and by every .blend file of a folder and its subfolders."""
    used_ids = {asset_data.catalog_id for asset_data in all_assets()}
    for blend_file in iterate_blend_files_under(folder):
        with assets_of_blend_file(blend_file) as assets:
            used_ids.update(asset.asset_data.catalog_id for _, asset in assets)
    return used_ids


def remove_empty_catalogs(catalog_filepath):
    # A definition file is shared by all the files below it: they all have to be read before removing anything
    helper = CatalogsHelper(catalog_filepath)
    used_ids = get_catalog_ids_used_under(catalog_filepath.parent)
    filter_name = get_from_cache(AssetFilterSettings).filter_name
    empty_catalogs = {}
    for line in helper.iterate_over_catalogs():
        uuid, tree, _ = helper.catalog_info_from_line(line)
        if uuid not in used_ids and (not filter_name.active or filter_name.filter(tree)):
            empty_catalogs[uuid] = tree
    for uuid, tree in empty_catalogs.items():
        helper.remove_catalog_by_uuid(uuid)
        Logger.display(f"Removed empty catalog '{tree}'")


class CatalogRemoveEmptyOperatorProperties(PropertyGroup, BaseOperatorProps):
    def run_in_file(self, attributes=None):
        helper = CatalogsHelper()
        if helper.has_catalogs:
            remove_empty_catalogs(helper.catalog_filepath)
        return False


class ABU_OT_catalog_remove_empty(Operator, BatchFolderOperator):
    bl_idname = "abu.catalog_remove_empty"
    bl_label = "Batch Remove Empty Catalogs"

    operator_settings: PointerProperty(type=CatalogRemoveEmptyOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=False, filter_type=False, filter_selection=False)

    def execute(self, context):
        # Only the definition files are written, so this runs once here instead of once per processed file
        self.write_filepath_to_cache()
        library_settings = get_from_cache(LibraryExportSettings)
        try:
            if library_settings.source == LibraryType.FileCurrent.value:
                if not bpy.data.is_saved:
                    self.report({"ERROR"}, "Save the file first: its catalog definition file is found from its folder.")
                    return {"CANCELLED"}
                get_current_operator_properties().run_in_file()
            else:
                files = self.filter_files(library_settings.get_files(self.file_extension))
                definition_files = {CatalogsHelper.find_catalog_file(file.parent) for file in files} - {None}
                if library_settings.source == LibraryType.UserLibrary.value:
                    # What is above a user library does not belong to it
                    library_folder = Path(library_settings.library_user_path)
                    definition_files = {f for f in definition_files if f.is_relative_to(library_folder)}
                for definition_file in definition_files:
                    remove_empty_catalogs(definition_file)
        except OSError as error:
            self.report({"ERROR"}, f"No catalog was removed from this library: {error}")
            return {"CANCELLED"}
        return {"FINISHED"}
