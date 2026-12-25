"""Helpers for the tests that start other Blender processes."""

import time

import bpy

from asset_browser_utilities.core.process.batch import get_running_batch, update_running_batch

TIMEOUT = 60  # Seconds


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
