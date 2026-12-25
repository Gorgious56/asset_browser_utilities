# Regression guard for: Convert added the default cube to the model, could not apply the decimation, saved two models
# of a folder to the same file and did not find .glb files
# Structural cause: fixed at module/convert/gtlf/main.py::ModelConvertOperatorProperties.run_in_file and
# module/convert/gtlf/tool.py
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.process.batch import start_batch
from asset_browser_utilities.core.test.process import can_start_blender, wait_for_batch
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.convert.gtlf.main import (
    ABU_OT_ModelConvert,
    ModelConvertOperatorProperties,
    unpack_images_into,
)


def _files_of_the_chosen_type(settings):
    """The files the operator looks for, given the type chosen in its dialog."""
    return settings.get_files(ABU_OT_ModelConvert.file_extensions.fget(None))


def _export_grid(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4)
    filepath.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(filepath))


def test_each_model_of_a_folder_is_converted_alone(filepath):
    if not can_start_blender():
        return
    op_props = TestOperator(filepath, ModelConvertOperatorProperties).op_props
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "floor"
    _export_grid(folder / "first.glb")
    _export_grid(folder / "second.gltf")
    settings = get_from_cache(LibraryExportSettings)
    settings.source = LibraryType.FolderExternal.value
    settings.folder = str(folder)
    op_props.file_extension = "gltf"
    op_props.target_faces = 8
    op_props.apply_decimate = True

    batch = start_batch("Test", _files_of_the_chosen_type(settings), open_files=False)
    wait_for_batch()

    assert not batch.queue.failed
    assert sorted(file.name for file in folder.glob("*.blend")) == ["first.blend", "second.blend"]
    for file in folder.glob("*.blend"):
        bpy.ops.wm.open_mainfile(filepath=str(file))
        assert [o.name for o in bpy.data.objects] == [file.stem]
        mesh = bpy.data.objects[0].data
        assert len(mesh.polygons) < 32, "The decimation was not applied"
        assert max(abs(v.co.z) for v in mesh.vertices) < 0.01, "Something was joined to the flat grid"


def _export_textured_plane(filepath, red):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.mesh.primitive_plane_add()
    image = bpy.data.images.new("Image_0", 4, 4)
    image.pixels = [red, 0.0, 0.0, 1.0] * 16
    image.pack()
    material = bpy.data.materials.new("Painted")
    material.use_nodes = True
    texture = material.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    bpy.context.object.data.materials.append(material)
    bpy.ops.export_scene.gltf(filepath=str(filepath))


def test_two_models_of_a_folder_keep_their_own_textures(filepath):
    if not can_start_blender():
        return
    op_props = TestOperator(filepath, ModelConvertOperatorProperties).op_props
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _export_textured_plane(folder / "dark.glb", 0.0)
    _export_textured_plane(folder / "red.glb", 1.0)
    settings = get_from_cache(LibraryExportSettings)
    settings.source = LibraryType.FolderExternal.value
    settings.folder = str(folder)
    op_props.file_extension = "gltf"

    batch = start_batch("Test", _files_of_the_chosen_type(settings), open_files=False)
    wait_for_batch()

    assert not batch.queue.failed
    for name, red in (("dark", 0.0), ("red", 1.0)):
        bpy.ops.wm.open_mainfile(filepath=str(folder / f"{name}.blend"))
        image = next(i for i in bpy.data.images if i.source == "FILE")
        image.reload()
        assert round(image.pixels[0]) == red, name


def test_images_whose_names_give_the_same_file_name_are_not_overwritten(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "model.blend"))
    for name, red in (("wood diffuse", 0.0), ("wood.diffuse", 1.0)):
        image = bpy.data.images.new(name, 4, 4)
        image.pixels = [red, 0.0, 0.0, 1.0] * 16
        image.file_format = "PNG"
        image.pack()

    unpack_images_into("//textures")

    for name, red in (("wood diffuse", 0.0), ("wood.diffuse", 1.0)):
        bpy.data.images[name].reload()
        assert round(bpy.data.images[name].pixels[0]) == red, name
