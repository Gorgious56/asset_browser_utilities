# Regression guard for: hair curves and lights were offered as asset types but could not be imported
# Structural cause: fixed at core/library/tool.py::get_blend_data_name_from_directory
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.library.tool import (
    append_asset,
    get_blend_data_name,
    get_blend_data_name_from_directory,
    get_directory_name,
)


def test_each_type_of_asset_is_appended_from_its_container(filepath):
    library = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "library.blend"
    bpy.ops.wm.read_homefile(use_empty=True)
    blocks = {bpy.data.hair_curves.new("hair"), bpy.data.lights.new("lamp", "POINT")}
    directories = [(get_directory_name(block), block.name, get_blend_data_name(block)) for block in blocks]
    bpy.data.libraries.write(str(library), blocks, fake_user=True)
    bpy.ops.wm.read_homefile(use_empty=True)

    for directory, name, container in directories:
        assert append_asset(str(library), directory, name).name == name
        assert name in getattr(bpy.data, container)


def test_every_type_of_the_asset_browser_has_a_container(filepath):
    for id_type in bpy.types.AssetRepresentation.bl_rna.properties["id_type"].enum_items:
        assert hasattr(bpy.data, get_blend_data_name_from_directory(id_type.identifier)), id_type.identifier
