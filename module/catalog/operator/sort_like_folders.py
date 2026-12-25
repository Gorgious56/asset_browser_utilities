from asset_browser_utilities.module.catalog.tool import CatalogsHelper
from asset_browser_utilities.module.catalog.tree import catalog_tree_of
from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, BoolProperty

from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps


class CatalogSortLikeFoldersOperatorProperties(PropertyGroup, BaseOperatorProps):
    are_assets_in_subfolders: BoolProperty(
        description="Check this if each asset is located in its own individual subfolder",
        default=False,
    )

    def draw(self, layout, context=None):
        layout.prop(self, "are_assets_in_subfolders", text="Assets are contained in individual folders")

    def prepare(self, files):
        for file in files:
            self._ensure_catalog_of(file)

    def run_in_file(self, attributes=None):
        uuid = self._ensure_catalog_of(attributes["filepath"])
        if uuid is None:
            return False
        changed_file = False
        for asset in self.get_assets():
            asset_data = asset.asset_data
            if asset_data.catalog_id != uuid:
                asset_data.catalog_id = uuid
                changed_file = True
                Logger.display(f"{repr(asset)} has been moved to catalog {uuid}")
        return changed_file

    def _ensure_catalog_of(self, filepath):
        """Return the id of the catalog that mirrors the folders of a file, or None if it gets none."""
        settings = get_from_cache(LibraryExportSettings)
        root_folder = settings.root_folder
        tree = catalog_tree_of(filepath, root_folder, self.are_assets_in_subfolders)
        if tree is None:
            return None
        if settings.source == LibraryType.UserLibrary.value:
            helper = CatalogsHelper()  # Blender only reads the file of the library itself
        else:
            helper = CatalogsHelper(
                CatalogsHelper.find_catalog_file(root_folder) or root_folder / CatalogsHelper.CATALOGS_FILENAME
            )
        return helper.ensure_or_create_catalog_definition(tree)


class ABU_OT_catalog_sort_like_folders(Operator, BatchFolderOperator):
    ui_library = (LibraryType.UserLibrary.value, LibraryType.FolderExternal.value)
    bl_idname = "abu.catalog_sort_like_folders"
    bl_label = "Create Folder Structure"

    operator_settings: PointerProperty(type=CatalogSortLikeFoldersOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True)
