import webbrowser
from pathlib import Path

import bpy

from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.module.asset.tool import get_selected_linked_libraries_in_outliner


def get_openable_blend_file(library_path, parent_library=None):
    """Return the absolute path of a library's file, or None if it is not an existing .blend file."""
    path = Path(bpy.path.abspath(library_path, library=parent_library)).resolve()
    return path if path.suffix.lower() == ".blend" and path.is_file() else None


class ABU_OT_open_asset_folder(bpy.types.Operator):
    bl_idname = "abu.open_linked_object_blend_file"
    bl_label = "Open Linked Object's Blend File"
    bl_options = {"UNDO", "REGISTER"}

    @classmethod
    def poll(cls, context):
        return len(list(get_selected_linked_libraries_in_outliner(context))) > 0

    def execute(self, context):
        for library in get_selected_linked_libraries_in_outliner(context):
            library_path = library.filepath
            path = get_openable_blend_file(library_path, library.parent)
            if path is None:
                Logger.display(f"Not an existing .blend file: '{library_path}'")
                self.report({"WARNING"}, f"Not an existing .blend file: '{library_path}'")
            else:
                webbrowser.open(path.as_uri())
        return {"FINISHED"}
