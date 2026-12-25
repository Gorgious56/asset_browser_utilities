# Regression guard for: appending over a linked data-block of the same name failed; nested collections were duplicated
# Structural cause: fixed at core/library/tool.py::append_asset
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.library.tool import append_asset, link_asset
from asset_browser_utilities.module.asset.test.tool import save_with_materials


def test_appending_next_to_a_linked_material_of_the_same_name(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    save_with_materials(folder, "linked.blend", ("Wood", 0.1))
    save_with_materials(folder, "library.blend", ("Wood", 0.9))
    save_with_materials(folder, "work.blend")
    link_asset(str(folder / "linked.blend"), "material", "Wood")

    appended = append_asset(str(folder / "library.blend"), "material", "Wood")

    assert (appended.library, round(appended.roughness, 2)) == (None, 0.9)
    assert len(bpy.data.materials) == 2


def test_replacing_a_nested_collection_leaves_it_where_it_was(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    bpy.ops.wm.read_homefile(use_empty=True)
    chairs = bpy.data.collections.new("Chairs")
    chairs.asset_mark()
    bpy.context.scene.collection.children.link(chairs)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "library.blend"))
    bpy.context.scene.collection.children.unlink(chairs)
    props = bpy.data.collections.new("Props")
    bpy.context.scene.collection.children.link(props)
    props.children.link(chairs)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "work.blend"))

    append_asset(str(folder / "library.blend"), "collection", "Chairs")

    assert [c.name for c in bpy.context.scene.collection.children] == ["Props"]
    assert [c.name for c in bpy.data.collections["Props"].children] == ["Chairs"]
