# Regression guard for: Link, Relocate and Update discarded unsaved work when their dialog opened
# Structural cause: fixed at module/library/link/prop.py::AssetLibraryDummy.init_assets
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings
from asset_browser_utilities.module.library.link.operator.relocate import AssetLinkRelocateOperatorProperties


def _add_material_asset(name):
    material = bpy.data.materials.new(name)
    material.asset_mark()
    return material


def test_listing_a_library_keeps_the_unsaved_work_of_the_current_file(filepath):
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    library = root / "library"
    library.mkdir()
    bpy.ops.wm.read_homefile(use_empty=True)
    _add_material_asset("in library")
    bpy.ops.wm.save_as_mainfile(filepath=str(library / "asset.blend"))
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(root / "work.blend"))
    bpy.data.materials.new("not saved yet")
    libraries = bpy.context.preferences.filepaths.asset_libraries
    libraries.new(name="test", directory=str(library))
    get_from_cache(LibraryExportSettings).library_user_path = libraries[-1].path
    dummy = get_from_cache(AssetLinkRelocateOperatorProperties).library

    try:
        dummy.populate()
    finally:
        bpy.ops.preferences.asset_library_remove(index=len(libraries) - 1)

    assert "not saved yet" in bpy.data.materials
    assert bpy.data.filepath == str(root / "work.blend")
    assert [(a.name, a.directory, a.blenddata_name, bool(a.uuid)) for a in dummy.assets] == [
        ("in library", "material", "materials", True)
    ]
