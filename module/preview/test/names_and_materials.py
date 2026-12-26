# Regression guard for: Extract Previews wrote "Brick.001.png" next to an image named "Brick", and Select Diffuse
# Texture failed on an empty material slot and ignored material assets
# Structural cause: fixed at module/preview/operator/extract.py and module/preview/tool.py
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.preview.operator.extract import PreviewExtractOperatorProperties
from asset_browser_utilities.module.preview.tool import ensure_diffuse_texture_is_selected


def test_an_image_of_the_same_name_does_not_rename_the_preview(filepath):
    test_op = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True)
    folder = Path(bpy.data.filepath).parent
    bpy.data.images.new("object_mesh_asset", 1, 1)

    test_op.execute()

    assert (folder / "object_mesh_asset.png").exists()
    assert not (folder / "object_mesh_asset.001.png").exists()


def test_two_assets_of_the_same_name_get_two_previews(filepath):
    test_op = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True)
    folder = Path(bpy.data.filepath).parent
    material = bpy.data.materials.new("object_mesh_asset")
    material.asset_mark()
    material.preview_ensure().image_size = (2, 2)
    material.preview.image_pixels_float = [0.5] * 16

    test_op.execute()

    assert {file.name for file in folder.glob("object_mesh_asset*.png")} == {
        "object_mesh_asset.png",
        "object_mesh_asset_object.png",
    }


def _material_with_a_texture():
    material = bpy.data.materials.new("Textured")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    nodes.active = shader
    return material, texture


def test_the_diffuse_texture_of_a_material_asset_is_selected(filepath):
    material, texture = _material_with_a_texture()

    ensure_diffuse_texture_is_selected(material)

    assert material.node_tree.nodes.active == texture


def test_an_empty_material_slot_is_skipped(filepath):
    material, texture = _material_with_a_texture()
    mesh = bpy.data.meshes.new("Two slots")
    mesh.materials.append(None)
    mesh.materials.append(material)

    ensure_diffuse_texture_is_selected(bpy.data.objects.new("Two slots", mesh))

    assert material.node_tree.nodes.active == texture
