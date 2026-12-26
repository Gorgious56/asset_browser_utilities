# Regression guard for: reading the current file listed every data-block twice
# Structural cause: fixed at core/library/tool.py::_container_properties
import bpy

from asset_browser_utilities.core.library.tool import iterate_over_containers


def test_every_data_block_is_listed_once_with_its_container(filepath):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.data.materials.new("Wood")

    listed = [(name, block.name) for name, block in iterate_over_containers() if block.name == "Wood"]

    assert listed == [("materials", "Wood")]
