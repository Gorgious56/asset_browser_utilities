# Regression guard for: with Overwrite off, a skipped asset could replace the local one through Link Back
# Structural cause: fixed at module/asset/export/operator.py::AssetExportOperatorProperties
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.export.operator import ABU_OT_asset_export, AssetExportOperatorProperties
from asset_browser_utilities.module.asset.test.tool import save_with_materials


def _export_wood(filepath, target):
    """Export the "Wood" of a new source file to `target` with Overwrite off. Returns the operator settings."""
    source = target.parent / "source.blend"
    save_with_materials(target.parent, source.name, ("Wood", 0.9))
    test_op = TestOperator(filepath, AssetExportOperatorProperties, filter_assets=True, filter_types={"materials"})
    bpy.ops.wm.open_mainfile(filepath=str(source))
    test_op.op_props.overwrite = False
    test_op.op_props.individual_files = False
    test_op.op_props.export_filepath = str(target)
    test_op.op_props.init_before_exec()
    return test_op.op_props


def test_an_asset_already_in_the_target_is_not_listed_for_export_nor_link_back(filepath):
    target = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "target.blend"
    save_with_materials(target.parent, target.name, ("Wood", 0.1))

    op_props = _export_wood(filepath, target)

    assert [a.name for export in op_props.file_exports for a in export.assets] == []


def test_a_new_target_gets_the_asset_even_if_the_startup_file_has_the_same_name(filepath):
    target = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "target.blend"
    op_props = _export_wood(filepath, target)
    # The process that writes a new target starts on the startup file
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.data.materials.new("Wood").roughness = 0.2

    op_props.run_in_file({"file_index": 0})

    bpy.ops.wm.open_mainfile(filepath=str(target))
    assert round(bpy.data.materials["Wood"].roughness, 2) == 0.9


def test_only_the_assets_that_were_exported_are_linked_back(filepath):
    target = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "target.blend"
    _export_wood(filepath, target)
    wood = bpy.data.materials["Wood"]
    operator = SimpleNamespace(_link_back=True)

    ABU_OT_asset_export.on_finish(operator, succeeded_files=[])
    assert wood.asset_data

    bpy.data.libraries.write(str(target), {wood})
    ABU_OT_asset_export.on_finish(operator, succeeded_files=[str(target)])
    assert not wood.asset_data
    assert [library.filepath for library in bpy.data.libraries] == [str(target)]
