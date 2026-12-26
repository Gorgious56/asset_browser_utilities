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


def _extract_at_root(filepath, root, files):
    op_props = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True).op_props
    library = get_from_cache(LibraryExportSettings)
    library.source, library.folder = LibraryType.FolderExternal.value, str(root)
    op_props.place_at_root = True
    op_props.prepare(files)
    for file in files:
        bpy.ops.wm.open_mainfile(filepath=str(file))
        get_from_cache(PreviewExtractOperatorProperties).run_in_file()
    return sorted(image.name for image in root.glob("*.png"))


def test_assets_of_the_same_name_in_two_files_each_get_a_preview_at_the_root(filepath):
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [root / "oak.blend", root / "sub" / "pine.blend"]
    _save_with_previews(files[0], "Wood", "Bark", "wood_sub_pine")
    _save_with_previews(files[1], "wood")

    written = _extract_at_root(filepath, root, files)

    assert written == [
        "Bark.png",
        "Wood_oak.png",
        "wood_sub_pine.png",  # The asset of that name
        "wood_sub_pine_2.png",
    ]


def test_place_at_root_left_on_by_a_preset_does_not_reach_the_current_file(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    op_props = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True).op_props
    _save_with_previews(folder / "oak.blend", "Wood")
    op_props = get_from_cache(PreviewExtractOperatorProperties)
    op_props.place_at_root = True
    get_from_cache(LibraryExportSettings).folder = str(folder / "elsewhere")

    op_props.run_in_file()

    assert (folder / "Wood.png").exists()


def test_a_name_with_its_type_does_not_take_the_preview_of_another_asset(filepath):
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [root / "a.blend", root / "b.blend"]
    _save_with_previews(files[0], "Wood")
    mesh = bpy.data.meshes.new("Wood")
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("Wood", mesh))
    obj = bpy.data.objects["Wood"]
    obj.asset_mark()
    preview = obj.preview_ensure()
    preview.image_size = (2, 2)
    preview.image_pixels_float = [1.0] * 16
    bpy.ops.wm.save_mainfile()
    _save_with_previews(files[1], "Wood", "Wood_a_object")

    written = _extract_at_root(filepath, root, files)

    assert written == ["Wood_a.png", "Wood_a_object.png", "Wood_a_object_2.png", "Wood_b.png"]


def test_a_long_path_still_gives_a_name_the_file_system_accepts(filepath):
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [root / ("a" * 100) / ("b" * 100) / "one.blend", root / "two.blend"]
    files[0].parent.parent.mkdir()
    for file in files:
        _save_with_previews(file, "Wood")

    written = _extract_at_root(filepath, root, files)

    assert len(written) == 2 and max(len(name.encode()) for name in written) <= 255
