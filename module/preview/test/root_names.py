# Regression guard for: with Place at Root, assets of the same name in different files overwrote each other's preview
# Structural cause: fixed at module/preview/operator/extract.py::PreviewExtractOperatorProperties.prepare
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.preview.operator.extract import PreviewExtractOperatorProperties


def _save_with_previews(filepath, *material_names):
    bpy.ops.wm.read_homefile(use_empty=True)
    for name in material_names:
        material = bpy.data.materials.new(name)
        material.asset_mark()
        preview = material.preview_ensure()
        preview.image_size = (2, 2)
        preview.image_pixels_float = [1.0] * 16
    filepath.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath))


def test_assets_of_the_same_name_in_two_files_each_get_a_preview_at_the_root(filepath):
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [root / "oak.blend", root / "sub" / "pine.blend"]
    _save_with_previews(files[0], "Wood", "Bark")
    _save_with_previews(files[1], "wood")
    op_props = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True).op_props
    library = get_from_cache(LibraryExportSettings)
    library.source, library.folder = LibraryType.FolderExternal.value, str(root)
    op_props.place_at_root = True
    op_props.prepare(files)

    for file in files:
        bpy.ops.wm.open_mainfile(filepath=str(file))
        op_props = get_from_cache(PreviewExtractOperatorProperties)
        op_props.run_in_file()

    assert sorted(image.name for image in root.glob("*.png")) == ["Bark.png", "Wood_oak.png", "wood_sub_pine.png"]
