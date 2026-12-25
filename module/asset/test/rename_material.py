# Regression guard for: Rename Object's Material gave an empty name, did nothing, or ignored "Same as Asset"
# Structural cause: fixed at module/asset/operation.py::rename_each_once
import bpy

from asset_browser_utilities.module.asset.operation import RenameMaterialOperation


def _two_objects_sharing_a_material():
    bpy.ops.wm.read_homefile(use_empty=True)
    material = bpy.data.materials.new("Wood")
    objects = []
    for name in ("Chair", "Table"):
        mesh = bpy.data.meshes.new(name)
        mesh.materials.append(material)
        objects.append(bpy.data.objects.new(name, mesh))
    return objects, material


def test_the_material_is_renamed_once_according_to_the_mode(filepath):
    cases = [
        (("Set", "Oak", "", False), "Oak"),
        (("Prefix", "Old_", "", False), "Old_Wood"),
        (("Replace", "Stee", "Woo", False), "Steed"),
        (("Set", "ignored", "", True), "Chair"),
        (("Replace", "X", "", False), "Wood"),
    ]

    for (mode, value, value_from, same_as_asset), expected in cases:
        objects, material = _two_objects_sharing_a_material()

        RenameMaterialOperation.OPERATION(objects, mode, value, value_from, same_as_asset, 0)

        assert material.name == expected, mode
