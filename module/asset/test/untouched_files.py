# Regression guard for: files were saved again, and their backup deleted, when nothing matched
# Structural cause: fixed at core/operator/tool.py::BaseOperatorProps.run_in_file and core/file/save.py::save_file
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.file.save import save_file
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.asset.operator.mark import AssetMarkOperatorProperties
from asset_browser_utilities.module.asset.operator.unmark import AssetUnmarkOperatorProperties
from asset_browser_utilities.module.catalog.operator.move_from_a_to_b import CatalogMoveFromAToBOperatorProperties
from asset_browser_utilities.module.catalog.operator.move_to import CatalogMoveOperatorProperties
from asset_browser_utilities.module.catalog.operator.remove_from import CatalogRemoveFromOperatorProperties
from asset_browser_utilities.module.catalog.test.tool import CATALOG_FROM_UUID, CATALOG_TO_UUID
from asset_browser_utilities.module.custom_operation.operator.operation_custom import OperationCustomOperatorProperties


def test_an_operation_that_matches_no_asset_does_not_ask_to_save(filepath):
    for op_props_class in (
        AssetUnmarkOperatorProperties,
        AssetMarkOperatorProperties,
        CatalogMoveOperatorProperties,
        OperationCustomOperatorProperties,
    ):
        # No object of the file is a speaker once they are removed
        test_op = TestOperator(
            filepath, op_props_class, filter_assets=True, filter_types={"objects"}, filter_object_types={"SPEAKER"}
        )
        for speaker in [o for o in bpy.data.objects if o.type == "SPEAKER"]:
            bpy.data.objects.remove(speaker)

        assert test_op.execute() is False, op_props_class.__name__


def test_moving_from_an_unused_catalog_does_not_ask_to_save(filepath):
    test_op = TestOperator(filepath, CatalogMoveFromAToBOperatorProperties, filter_assets=True)
    for catalog, uuid in ((test_op.op_props.catalog_from, CATALOG_FROM_UUID), (test_op.op_props.catalog_to, CATALOG_TO_UUID)):
        catalog.allow = catalog.active = True
        catalog.catalog = uuid
    test_op.execute()

    assert test_op.execute() is False


def test_removing_from_an_unused_catalog_does_not_ask_to_save(filepath):
    test_op = TestOperator(filepath, CatalogRemoveFromOperatorProperties, filter_assets=True)
    test_op.op_props.filter = False
    test_op.execute()

    assert test_op.execute() is False


def _save_twice():
    """A file and the backup the user got from an earlier save."""
    path = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "file.blend"
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.save_mainfile()
    return path, Path(f"{path}1")


def test_saving_keeps_a_backup_that_existed_before_the_run(filepath):
    path, backup = _save_twice()
    assert backup.exists()

    save_file(remove_backup=True)

    assert backup.exists()


def test_saving_removes_the_backup_made_by_the_run(filepath):
    path, backup = _save_twice()
    backup.unlink()

    save_file(remove_backup=True)

    assert not backup.exists()
