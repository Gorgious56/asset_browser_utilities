from asset_browser_utilities.core.library.prop import LibraryType
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.tool import append_asset, NameConflict
from asset_browser_utilities.core.filter.main import AssetFilterSettings

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.module.asset.prop import SelectedAssetRepresentations
import bpy
from bpy.types import Operator, PropertyGroup
from bpy.types import Operator
from bpy.props import PointerProperty

from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps


class AssetImportOperatorProperties(PropertyGroup, BaseOperatorProps):
    link_type: bpy.props.EnumProperty(
        items=(
            ("Append",) * 3,
            ("Link",) * 3,
        )
    )
    source: bpy.props.EnumProperty(
        name="Source",
        items=(
            ("Asset Browser Selection",) * 3,
        ),
    )

    def draw(self, layout, context=None):
        layout.prop(self, "link_type", text="")
        layout.box().prop(self, "source", text="")

    def run_in_file(self, attributes=None):
        if self.source == "Asset Browser Selection":
            selected_assets_prop = get_from_cache(SelectedAssetRepresentations)
            for asset_representation in selected_assets_prop.assets:
                if asset_representation.is_local:
                    continue
                name_filter = get_from_cache(AssetFilterSettings).filter_name
                if not name_filter.filter(asset_representation.name):
                    continue
                asset = append_asset(
                    asset_representation.full_library_path,
                    asset_representation.id_type,
                    asset_representation.name,
                    link=self.link_type == "Link",
                    on_conflict=NameConflict.KEEP_BOTH,
                )
                Logger.display(f"{self.link_type}ed {repr(asset)} from {asset_representation.full_library_path}")


class ABU_OT_asset_mark(Operator, BatchFolderOperator):
    bl_idname: str = "abu.asset_import"
    bl_label: str = "Batch Import Assets"
    bl_description: str = "Batch Import Assets"

    operator_settings: PointerProperty(type=AssetImportOperatorProperties)
    ui_library = LibraryType.FileCurrent.value

    def invoke(self, context, event):
        return self._invoke(context, filter_type=False, filter_selection=False)
