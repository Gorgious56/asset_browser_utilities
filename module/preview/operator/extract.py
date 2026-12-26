from pathlib import Path

import numpy as np
import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import BoolProperty, PointerProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import sanitize_file_name
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.tool import get_directory_name
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.preview.tool import create_image


class PreviewExtractOperatorProperties(PropertyGroup, BaseOperatorProps):
    place_at_root: BoolProperty(
        name="Place at Root",
        description="Toggle ON to save the thumbnails at the root of the library.\nOtherwise each thumbnail will be placed alongside each blend file",
        default=False,
    )

    def draw(self, layout, context=None):
        if get_from_cache(LibraryExportSettings).source != LibraryType.FileCurrent.value:
            layout.prop(self, "place_at_root", icon="FILEBROWSER")

    def run_in_file(self, attributes=None):
        written = set()  # Previews of this file: two assets of different types may share a name
        for asset in self.get_assets():
            if asset.preview is not None:
                self.save_preview(asset, written)
        return False

    def save_preview(self, asset, written):
        if self.place_at_root:
            folder = Path(get_from_cache(LibraryExportSettings).folder)
        else:
            folder = Path(bpy.data.filepath).parent
        stem = sanitize_file_name(asset.name)
        if stem in written:
            stem = f"{stem}_{get_directory_name(asset)}"
        width, height = asset.preview.image_size
        pixels = np.empty(width * height * 4, dtype=np.float32)
        if not pixels.size:
            Logger.display(f"Could not save thumbnail from '{asset.name}'")
            return
        asset.preview.image_pixels_float.foreach_get(pixels)
        image = create_image(asset.name, width, height)
        image.file_format = "PNG"
        # Not from the name of the image: Blender adds ".001" when another one already has it
        image.filepath = str(folder / f"{stem}.png")
        image.pixels.foreach_set(pixels)
        image.save()
        written.add(stem)
        Logger.display(f"Saved thumbnail from '{asset.name}' to '{image.filepath}'")
        bpy.data.images.remove(image)


class ABU_OT_preview_extract(Operator, BatchFolderOperator):
    bl_idname = "abu.preview_extract"
    bl_label = "Extract Previews to Disk"

    operator_settings: PointerProperty(type=PreviewExtractOperatorProperties)

    def invoke(self, context, event):
        self.filter_glob = ""
        return self._invoke(context, filter_assets=True, enforce_filebrowser=True)
