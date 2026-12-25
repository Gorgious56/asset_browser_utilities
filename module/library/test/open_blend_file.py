# Regression guard for: "Open Linked Object's Blend File" built a wrong address for relative paths
# Structural cause: fixed at module/library/operator/open_blend_file.py::get_openable_blend_file
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.module.library.operator.open_blend_file import get_openable_blend_file


def _current_file_in_new_folder():
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    (folder / "lib").mkdir()
    (folder / "lib" / "asset.blend").write_bytes(b"")
    (folder / "lib" / "notes.txt").write_bytes(b"")
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "work.blend"))
    return folder


def test_a_relative_library_path_is_resolved_from_the_current_file(filepath):
    folder = _current_file_in_new_folder()

    assert get_openable_blend_file("//lib/asset.blend") == (folder / "lib" / "asset.blend").resolve()


def test_only_an_existing_blend_file_is_opened(filepath):
    _current_file_in_new_folder()

    assert get_openable_blend_file("//lib/notes.txt") is None
    assert get_openable_blend_file("//lib/missing.blend") is None
