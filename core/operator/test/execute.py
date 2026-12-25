# Regression guard for: an operation on the current file never finished, so it could not be undone, and a run without
# any file to process replaced the menu by a progress bar until Blender was restarted
# Structural cause: fixed at core/operator/tool.py::BatchFolderOperator.execute
import tempfile

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.tool import BatchFolderOperator
from asset_browser_utilities.core.process.batch import get_running_batch
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.author.set import AuthorSetOperatorProperties


def test_an_operation_on_the_current_file_finishes_at_once(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True).op_props.author = "Zoé"

    result = bpy.ops.abu.author_set("EXEC_DEFAULT")

    assert result == {"FINISHED"}
    assert {b.asset_data.author for b in bpy.data.materials if b.asset_data} == {"Zoé"}


def test_a_run_without_any_file_stops_at_once(filepath):
    TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True)
    get_from_cache(LibraryExportSettings).source = LibraryType.FolderExternal.value

    result = bpy.ops.abu.author_set("EXEC_DEFAULT", directory=tempfile.mkdtemp(dir=bpy.app.tempdir))

    assert result == {"CANCELLED"}
    assert get_running_batch() is None


def test_closing_the_dialog_before_any_run_raises_no_error(filepath):
    BatchFolderOperator().cancel(bpy.context)
