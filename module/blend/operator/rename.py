from pathlib import Path

import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, EnumProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.blend.tool import plan_renames_to_folder_name


class BlendRenameOperatorProperties(PropertyGroup, BaseOperatorProps):
    mode: EnumProperty(items=(("Folder Name",) * 3,))

    def draw(self, layout, context=None):
        layout.prop(self, "mode")


class ABU_OT_blend_rename(Operator, BatchFolderOperator):
    bl_idname = "abu.blend_rename"
    bl_label = "Rename Blend File"

    operator_settings: PointerProperty(type=BlendRenameOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=False, filter_type=False, filter_selection=False)

    def process_selected_files(self, context, files):
        """Renaming needs no Blender per file, and doing it here makes the collisions visible."""
        filter_name = get_from_cache(AssetFilterSettings).filter_name
        open_files = [Path(bpy.data.filepath)] if bpy.data.filepath else []
        renames, skipped = plan_renames_to_folder_name(
            [file for file in files if filter_name.filter(file.stem)], locked_files=open_files
        )
        for source, target in renames:
            source.rename(target)
            Logger.display(f"Renamed {source} to {target}")
        summary = f"{len(renames)} file(s) renamed"
        if skipped:
            for file in skipped:
                Logger.display(f"Not renamed, the name is taken or the file is open: {file}")
            summary += f", {len(skipped)} left alone: name already taken or file open (see the system console)"
        self.report({"WARNING"} if skipped else {"INFO"}, summary)
        return {"FINISHED"}
