# Regression guard for: Update removed an asset from its users when its new version had another name
# Structural cause: fixed at module/library/link/tool.py::replace_with_asset_dummy
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy

from asset_browser_utilities.module.asset.test.tool import roughness_of, save_with_materials
from asset_browser_utilities.module.library.link.tool import replace_with_asset_dummy


def test_replacing_an_asset_with_a_renamed_one_gives_it_to_the_users_of_the_old_one(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    save_with_materials(folder, "library.blend", ("Oak", 0.9))
    wood_user = save_with_materials(folder, "work.blend", ("Wood", 0.1))[0]
    new_version = SimpleNamespace(filepath=str(folder / "library.blend"), directory="material", name="Oak")

    replace_with_asset_dummy(new_version, bpy.data.materials["Wood"])

    assert roughness_of(wood_user) == 0.9


def test_replacing_a_nested_object_with_a_renamed_one_does_not_add_it_to_the_scene_root(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    bpy.ops.wm.read_homefile(use_empty=True)
    new_object = bpy.data.objects.new("New", None)
    new_object.asset_mark()
    bpy.context.scene.collection.objects.link(new_object)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "library.blend"))
    bpy.ops.wm.read_homefile(use_empty=True)
    parent = bpy.data.collections.new("Parent")
    bpy.context.scene.collection.children.link(parent)
    parent.objects.link(bpy.data.objects.new("Old", None))
    new_version = SimpleNamespace(filepath=str(folder / "library.blend"), directory="object", name="New")

    replace_with_asset_dummy(new_version, bpy.data.objects["Old"])

    assert [o.name for o in parent.objects] == ["New"]
    assert [o.name for o in bpy.context.scene.collection.objects] == []
