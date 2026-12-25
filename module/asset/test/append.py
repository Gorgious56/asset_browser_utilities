# Regression guard for: Import and Export removed local data-blocks of the same name from their users
# Structural cause: fixed at core/library/tool.py::append_asset
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.export.operator import AssetExportOperatorProperties


def _add_material_asset(name, roughness):
    material = bpy.data.materials.new(name)
    material.asset_mark()
    material.roughness = roughness
    return material


def _add_user_of(material):
    mesh = bpy.data.meshes.new(f"user of {material.name}")
    mesh.use_fake_user = True  # Saved even though no object uses it
    mesh.materials.append(material)
    return mesh.name


def _roughness_of(mesh_name):
    return round(bpy.data.meshes[mesh_name].materials[0].roughness, 2)


def _save(folder, name, *materials):
    """Save a new file holding the given (name, roughness) material assets, each one used by a mesh."""
    bpy.ops.wm.read_homefile(use_empty=True)
    users = [_add_user_of(_add_material_asset(*material)) for material in materials]
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / name))
    return users


def _export(filepath, overwrite):
    """Export "Wood" and "Steel" to a target that already has a "Wood", and reopen the target."""
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    target_users = _save(folder, "target.blend", ("Wood", 0.1))
    _save(folder, "source.blend", ("Wood", 0.9), ("Steel", 0.5))
    test_op = TestOperator(filepath, AssetExportOperatorProperties)
    test_op.op_props.source_filepath = str(folder / "source.blend")
    test_op.op_props.overwrite = overwrite
    test_op.op_props.file_exports.clear()
    file_export = test_op.op_props.file_exports.add()
    file_export.filepath = str(folder / "target.blend")
    for name in ("Wood", "Steel"):
        asset = file_export.assets.add()
        asset.name = name
        asset.directory = "material"

    test_op.op_props.run_in_file({"thread_index": 0})

    bpy.ops.wm.open_mainfile(filepath=str(folder / "target.blend"))
    return target_users[0]


def test_exporting_with_overwrite_gives_the_new_asset_to_the_users_of_the_old_one(filepath):
    wood_user = _export(filepath, overwrite=True)

    assert _roughness_of(wood_user) == 0.9
    assert sorted(m.name for m in bpy.data.materials) == ["Steel", "Wood"]


def test_exporting_without_overwrite_adds_the_new_assets_and_leaves_the_existing_one(filepath):
    wood_user = _export(filepath, overwrite=False)

    assert _roughness_of(wood_user) == 0.1
    assert sorted(m.name for m in bpy.data.materials) == ["Steel", "Wood"]
