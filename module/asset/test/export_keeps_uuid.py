# Regression guard for: Export left the source file without the uuid it created, so the next export gave the same asset
# another identity, and Link and Update no longer recognised its copies
# Structural cause: fixed at module/asset/export/operator.py::init_before_exec
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.export.operator import AssetExportOperatorProperties
from asset_browser_utilities.module.asset.test.tool import save_with_materials


def _prepare_export(filepath, source):
    test_op = TestOperator(filepath, AssetExportOperatorProperties, filter_assets=True, filter_types={"materials"})
    bpy.ops.wm.open_mainfile(filepath=str(source))
    test_op.op_props.individual_files = False
    test_op.op_props.export_filepath = str(source.parent / "target.blend")
    test_op.op_props.init_before_exec()


def _uuid_tags_on_disk(source):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    return [tag.name for tag in bpy.data.materials["Wood"].asset_data.tags]


def _new_source():
    source = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "source.blend"
    save_with_materials(source.parent, source.name, ("Wood", 0.9))
    return source


def test_the_source_file_keeps_the_uuid_created_by_the_export(filepath):
    source = _new_source()

    _prepare_export(filepath, source)
    created = [tag.name for tag in bpy.data.materials["Wood"].asset_data.tags]

    assert _uuid_tags_on_disk(source) == created != []


def test_the_source_file_is_not_rewritten_when_its_assets_have_a_uuid(filepath):
    source = _new_source()
    _prepare_export(filepath, source)
    saved_at = source.stat().st_mtime_ns

    _prepare_export(filepath, source)

    assert source.stat().st_mtime_ns == saved_at


def test_no_uuid_is_left_behind_when_the_source_file_cannot_be_saved(filepath):
    source = _new_source()
    test_op = TestOperator(filepath, AssetExportOperatorProperties, filter_assets=True, filter_types={"materials"})
    bpy.ops.wm.open_mainfile(filepath=str(source))
    test_op.op_props.individual_files = False
    test_op.op_props.export_filepath = str(source.parent / "target.blend")
    source.parent.rename(source.parent.with_name(source.parent.name + "_moved"))  # Saving now fails

    try:
        test_op.op_props.init_before_exec()
    except RuntimeError:
        pass
    else:
        raise AssertionError("The export went on")

    assert not list(bpy.data.materials["Wood"].asset_data.tags)
