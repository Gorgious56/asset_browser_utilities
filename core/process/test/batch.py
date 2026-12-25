# Regression guard for: no external file could be processed outside Windows, errors were reported as successes, and
# files read the settings of the moment they started
# Structural cause: fixed at core/console/builder.py::build_blender_command and core/cache/run_settings.py
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.console.builder import build_blender_command
from asset_browser_utilities.core.library.reader import assets_of_blend_file
from asset_browser_utilities.core.process.batch import get_running_batch, start_batch, update_running_batch
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.author.set import AuthorSetOperatorProperties

TIMEOUT = 60  # Seconds


def _can_start_blender():
    if not bpy.app.binary_path:
        print("SKIPPED: the standalone bpy module has no Blender to start")
    return bool(bpy.app.binary_path)


def _wait_for_batch():
    deadline = time.monotonic() + TIMEOUT
    while get_running_batch():
        assert time.monotonic() < deadline, "The batch does not end"
        update_running_batch()
        time.sleep(0.05)


def _get_authors(filepath):
    with assets_of_blend_file(filepath) as assets:
        return {asset.asset_data.author for _, asset in assets}


def test_a_batch_processes_every_file_with_the_settings_of_its_start(filepath):
    if not _can_start_blender():
        return
    op_props = TestOperator(filepath, AuthorSetOperatorProperties, filter_assets=True).op_props
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "Bibliothèque de Rémi"
    folder.mkdir()
    good_files = [folder / "first one.blend", folder / "deuxième.blend"]
    for file in good_files:
        shutil.copy(filepath, file)
    broken_file = folder / "broken.blend"
    broken_file.write_text("Not a blend file")
    op_props.author = "Zoé"

    batch = start_batch("Test", [good_files[0], broken_file, good_files[1]])
    op_props.author = "Changed after the start"
    _wait_for_batch()

    assert set(batch.queue.succeeded) == {str(file) for file in good_files}
    assert [file for file, _ in batch.queue.failed] == [str(broken_file)]
    for file in good_files:
        assert _get_authors(file) == {"Zoé"}


def test_an_error_in_the_script_gives_a_failed_process(filepath):
    if not _can_start_blender():
        return
    script = Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / "fails.py"
    script.write_text("raise RuntimeError('Expected by the test')")

    assert subprocess.call(build_blender_command(script), timeout=TIMEOUT) != 0
