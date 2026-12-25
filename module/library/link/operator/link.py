import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty

from asset_browser_utilities.core.filter.container import get_all_assets_in_file
from asset_browser_utilities.core.library.prop import LibraryType
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.library.link.prop import AssetLibraryDummy
from asset_browser_utilities.module.library.link.tool import link_from_asset_dummy
from asset_browser_utilities.module.library.tool import ensure_asset_uuid


class AssetLinkOperatorProperties(PropertyGroup, BaseOperatorProps):
    library: PointerProperty(type=AssetLibraryDummy)

    def draw(self, layout, context=None):
        return

    def filter_files(self, files):
        self.library.populate()  # Here: the library may have been chosen in the dialog
        return [file for file in files if self.library.assets_to_link(str(file))]

    def run_in_file(self, attributes=None):
        roots_by_uuid = {copy.uuid: root for copy, root in self.library.assets_to_link(bpy.data.filepath)}
        should_save = False
        for asset in list(get_all_assets_in_file()):
            if root := roots_by_uuid.get(ensure_asset_uuid(asset)):
                link_from_asset_dummy(root, asset, purge=True)
                should_save = True
        return should_save


class ABU_OT_asset_link(Operator, BatchFolderOperator):
    ui_library = LibraryType.UserLibrary.value
    bl_idname = "abu.asset_link"
    bl_label = "Batch Link Assets"
    bl_description = "Batch link assets from an asset library"

    operator_settings: PointerProperty(type=AssetLinkOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True)
