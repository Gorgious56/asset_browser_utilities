# Regression guard for: Decimate failed on a mesh without any face
import bpy

from asset_browser_utilities.module.mesh.operation import decimate


def test_a_mesh_without_faces_is_left_alone(filepath):
    obj = bpy.data.objects.new("Empty mesh", bpy.data.meshes.new("Empty mesh"))

    decimate(obj, 100, apply=False)

    assert not obj.modifiers
