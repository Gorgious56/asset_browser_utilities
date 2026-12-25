# Regression guard for: Export without Overwrite stopped when a target was the current file
# Structural cause: fixed at module/asset/export/operator.py::discard_assets_already_in_their_target
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.export.operator import AssetExportOperatorProperties
from asset_browser_utilities.module.asset.test.tool import save_with_materials


def test_exporting_onto_the_current_file_without_overwrite_lists_nothing(filepath):
    source = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "source.blend"
    save_with_materials(source.parent, source.name, ("Wood", 0.9))
    test_op = TestOperator(filepath, AssetExportOperatorProperties, filter_assets=True, filter_types={"materials"})
    bpy.ops.wm.open_mainfile(filepath=str(source))
    test_op.op_props.overwrite = False
    test_op.op_props.individual_files = False
    test_op.op_props.export_filepath = str(source)

    test_op.op_props.init_before_exec()

    assert len(test_op.op_props.file_exports) == 0
