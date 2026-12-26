from collections import Counter
from pathlib import Path

import numpy as np
import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import BoolProperty, PointerProperty, CollectionProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import sanitize_file_name
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.tool import get_directory_name
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps
from asset_browser_utilities.core.prop import StringPropertyCollection

from asset_browser_utilities.module.preview.tool import create_image


def _names_of_assets_in(filepath):
    """The names are read without loading anything, so this stays fast on large libraries."""
    try:
        with bpy.data.libraries.load(str(filepath), assets_only=True) as (content, _):
            names = [getattr(content, container) for container in dir(content)]
            return {name for block_names in names if isinstance(block_names, list) for name in block_names}
    except OSError:
        return set()  # The process of this file reports the error


class PreviewExtractOperatorProperties(PropertyGroup, BaseOperatorProps):
    # State of a run, not a choice
    NOT_COPIED = ("stems_in_several_files",)

    stems_in_several_files: CollectionProperty(type=StringPropertyCollection)
    place_at_root: BoolProperty(
        name="Place at Root",
        description="Toggle ON to save the thumbnails at the root of the library.\nOtherwise each thumbnail will be placed alongside each blend file",
        default=False,
    )

    def draw(self, layout, context=None):
        if get_from_cache(LibraryExportSettings).source != LibraryType.FileCurrent.value:
            layout.prop(self, "place_at_root", icon="FILEBROWSER")

    def prepare(self, files):
        """At the root of the library, assets of the same name in different files would share one preview."""
        self.stems_in_several_files.clear()
        if not self.place_at_root:
            return
        # Ignoring case: "Wood.png" and "wood.png" are one file on Windows and macOS
        counts = Counter(
            stem for file in files for stem in {sanitize_file_name(name).casefold() for name in _names_of_assets_in(file)}
        )
        for stem, count in counts.items():
            if count > 1:
                self.stems_in_several_files.add().name = stem

    def run_in_file(self, attributes=None):
        written = set()  # Previews of this file: two assets of different types may share a name
        for asset in self.get_assets():
            if asset.preview is not None:
                self.save_preview(asset, written)
        return False

    def save_preview(self, asset, written):
        stem = sanitize_file_name(asset.name)
        if self.place_at_root:
            folder = get_from_cache(LibraryExportSettings).root_folder
            if stem.casefold() in {shared.name for shared in self.stems_in_several_files}:
                blend_file = Path(bpy.data.filepath).relative_to(folder).with_suffix("")
                stem = f"{stem}_{'_'.join(blend_file.parts)}"
        else:
            folder = Path(bpy.data.filepath).parent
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
