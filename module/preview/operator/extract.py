import json
from collections import Counter
from pathlib import Path

import numpy as np
import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import BoolProperty, PointerProperty, StringProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import sanitize_file_name
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.library.tool import get_directory_name
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps
from asset_browser_utilities.core.library.reader import assets_of_blend_file

from asset_browser_utilities.module.preview.tool import create_image


def _stems_of(filepath):
    """File names, without extension, the previews of the assets of a file would get."""
    try:
        with assets_of_blend_file(filepath) as assets:
            return {sanitize_file_name(asset.name) for _, asset in assets}
    except OSError:
        return set()  # The process of this file reports the error


def _names_at_root(files, root):
    """{file: {stem: name}} for the stems several files would give to the same preview at the root.

    Cases are ignored: "Wood.png" and "wood.png" are one file on Windows and macOS.
    """
    stems_by_file = {Path(file): _stems_of(file) for file in files}
    counts = Counter(folded for stems in stems_by_file.values() for folded in {stem.casefold() for stem in stems})
    taken = {folded for folded, count in counts.items() if count == 1}
    names = {}
    for file, stems in sorted(stems_by_file.items()):
        for stem in sorted(stems):
            if counts[stem.casefold()] == 1:
                continue
            base = f"{stem}_{'_'.join(file.relative_to(root).with_suffix('').parts)}"
            name, number = base, 1
            while name.casefold() in taken:
                number += 1
                name = f"{base}_{number}"
            taken.add(name.casefold())
            names.setdefault(str(file), {})[stem] = name
    return names


class PreviewExtractOperatorProperties(PropertyGroup, BaseOperatorProps):
    # State of a run, not a choice
    NOT_COPIED = ("names_at_root",)

    names_at_root: StringProperty()  # JSON of _names_at_root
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
        root = get_from_cache(LibraryExportSettings).root_folder
        self.names_at_root = json.dumps(_names_at_root(files, root) if self.place_at_root else {})

    def run_in_file(self, attributes=None):
        written = set()  # Previews of this file: two assets of different types may share a name
        for asset in self.get_assets():
            if asset.preview is not None:
                self.save_preview(asset, written)
        return False

    def save_preview(self, asset, written):
        stem = sanitize_file_name(asset.name)
        library = get_from_cache(LibraryExportSettings)
        # The dialog does not offer the option for the current file, but a preset can still hold it
        if self.place_at_root and library.source != LibraryType.FileCurrent.value:
            folder = library.root_folder
            names = json.loads(self.names_at_root or "{}")
            stem = names.get(str(Path(bpy.data.filepath)), {}).get(stem, stem)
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
