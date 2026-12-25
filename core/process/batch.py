import shutil
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.run_settings import save_run_settings
from asset_browser_utilities.core.console import execute_on_file
from asset_browser_utilities.core.console.builder import build_blender_command
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.preferences.tool import get_preferences
from asset_browser_utilities.core.process.queue import ProcessQueue

UPDATE_INTERVAL = 0.1  # Seconds


class Batch:
    """Process files with the current operator and settings, each one in its own Blender."""

    MAX_FILES_IN_SUMMARY = 10

    def __init__(self, name, files, open_files=True, max_running=None):
        self.name = name
        self._folder = Path(tempfile.mkdtemp(prefix="abu_batch_", dir=bpy.app.tempdir))
        # Written once: changing a setting during the run has no effect on the files that are still waiting
        settings_filepath = self._folder / "settings.json"
        save_run_settings(settings_filepath)
        self.queue = ProcessQueue(
            [
                (
                    str(file),
                    build_blender_command(
                        execute_on_file.__file__,
                        blend_filepath=file if open_files and Path(file).suffix == ".blend" else None,
                        file_index=index,
                        filepath=file,
                        settings=settings_filepath,
                    ),
                )
                for index, file in enumerate(files)
            ],
            max_running=max_running or get_preferences().max_threads,
        )

    def update(self):
        self.queue.update()
        if self.queue.is_finished:
            shutil.rmtree(self._folder, ignore_errors=True)
            for file, reason in self.queue.failed:
                Logger.display(f"Failed ({reason}): {file}")
            Logger.display(self.summary)

    @property
    def summary(self):
        failed = [file for file, _ in self.queue.failed]
        summary = f"{self.name}: {len(self.queue.succeeded)} done, {len(failed)} failed"
        if not failed:
            return summary
        lines = [f"{summary} (details in the system console):", *failed[: self.MAX_FILES_IN_SUMMARY]]
        if len(failed) > self.MAX_FILES_IN_SUMMARY:
            lines.append(f"and {len(failed) - self.MAX_FILES_IN_SUMMARY} more")
        return "\n".join(lines)


_running_batch = None


def get_running_batch():
    return _running_batch


def start_batch(name, files, open_files=True, max_running=None):
    """Return at once: the files are processed in the background, even if another file is opened meanwhile."""
    global _running_batch
    if _running_batch is not None:
        raise RuntimeError("Another batch is running")
    _running_batch = Batch(name, files, open_files, max_running)
    bpy.app.timers.register(update_running_batch, persistent=True)
    return _running_batch


def update_running_batch():
    """Return the delay before the next call, or None to stop, as Blender timers expect."""
    global _running_batch
    done_count = _running_batch.queue.done_count
    _running_batch.update()
    has_progressed = _running_batch.queue.done_count != done_count
    if _running_batch.queue.is_finished:
        _running_batch = None
    if has_progressed:
        redraw_asset_browsers()
    return UPDATE_INTERVAL if _running_batch else None


def redraw_asset_browsers():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "FILE_BROWSER":
                area.tag_redraw()


def unregister():
    global _running_batch
    if bpy.app.timers.is_registered(update_running_batch):
        bpy.app.timers.unregister(update_running_batch)
    _running_batch = None
