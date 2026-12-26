"""Helpers for the tests that start other Blender processes."""

import os
import tempfile
import time
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.process.batch import get_running_batch, update_running_batch
from asset_browser_utilities.core.test.prop import TestOperator

TIMEOUT = 60  # Seconds
SOURCE = Path(__file__).parent / "files" / "source.blend"


def can_start_blender():
    if not bpy.app.binary_path:
        print("SKIPPED: the standalone bpy module has no Blender to start")
    return bool(bpy.app.binary_path)


def wait_for_batch():
    deadline = time.monotonic() + TIMEOUT
    while get_running_batch():
        assert time.monotonic() < deadline, "The batch does not end"
        update_running_batch()
        time.sleep(0.05)


def process_two_files(operator, op_props_class, make_file, configure=None, **filters):
    """Run an operator on a folder of two files as the dialog does, through the real command line.

    make_file: fills an empty file, receiving the path it is saved to.
    configure: receives the settings of the operator and the folder of the files.
    Returns the files, which the caller opens to check what the processes wrote.
    """
    test_op = TestOperator(SOURCE, op_props_class, **filters)
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    files = [folder / "first.blend", folder / "second.blend"]
    for file in files:
        bpy.ops.wm.read_homefile(use_empty=True)
        make_file(file)
        bpy.ops.wm.save_as_mainfile(filepath=str(file))
    library = get_from_cache(LibraryExportSettings)
    library.source = LibraryType.FolderExternal.value
    if configure:
        configure(test_op.op_props, folder)

    assert operator("EXEC_DEFAULT", directory=f"{folder}{os.sep}") == {"RUNNING_MODAL"}
    batch = get_running_batch()
    wait_for_batch()

    assert not batch.queue.failed, batch.queue.failed
    return files
