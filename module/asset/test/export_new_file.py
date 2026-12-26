# Regression guard for: Export used the last saved version without saying so, and new files held the startup scene
# Structural cause: fixed at module/asset/export/operator.py::ABU_OT_asset_export.get_refusal and run_in_file
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.dialog import assert_refused
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.export.operator import AssetExportOperatorProperties
from asset_browser_utilities.module.asset.test.tool import save_with_materials


def _new_folder():
    return Path(tempfile.mkdtemp(dir=bpy.app.tempdir))


def test_a_new_file_only_holds_what_was_exported(filepath):
    folder = _new_folder()
    target = folder / "target.blend"
    save_with_materials(folder, "source.blend", ("Wood", 0.9))
    test_op = TestOperator(filepath, AssetExportOperatorProperties, filter_assets=True, filter_types={"materials"})
    bpy.ops.wm.open_mainfile(filepath=str(folder / "source.blend"))
    test_op.op_props.individual_files = False
    test_op.op_props.export_filepath = str(target)
    test_op.op_props.init_before_exec()
    uuid_tag = bpy.data.materials["Wood"].asset_data.tags[0].name
    # The process that writes a new target starts on the startup file
    bpy.ops.wm.read_homefile()

    test_op.op_props.run_in_file({"file_index": 0})

    bpy.ops.wm.open_mainfile(filepath=str(target))
    assert not bpy.data.objects
    assert [material.name for material in bpy.data.materials if material.asset_data] == ["Wood"]
    # The uuid was added by the export, after the source file was saved
    assert [tag.name for tag in bpy.data.materials["Wood"].asset_data.tags] == [uuid_tag]


def test_a_file_that_was_never_saved_is_refused(filepath):
    TestOperator(filepath, AssetExportOperatorProperties)
    bpy.ops.wm.read_homefile(use_empty=True)

    assert_refused(bpy.ops.abu.asset_export, "Save the file first", filepath=str(_new_folder() / "target.blend"))
