from pathlib import Path
import os
import bpy
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.preferences.tool import get_preferences


def save_if_file_exists_and_is_dirty():
    if bpy.data.is_saved and bpy.data.is_dirty:
        save_file()


def is_ascii_alnum(character):
    return "A" <= character <= "Z" or "a" <= character <= "z" or "0" <= character <= "9"


def sanitize_filepath(filepath, replace_with="_"):
    filepath_pathlib = Path(filepath)
    stem = filepath_pathlib.stem
    new_stem = ""
    for char in stem:
        new_stem += char if is_ascii_alnum(char) else replace_with
    filepath_pathlib = filepath_pathlib.with_stem(new_stem.strip())
    return str(filepath_pathlib)


def sanitize_file_name(name, replace_with="_"):
    """Replace what a file name cannot hold. Unlike sanitize_filepath, accents and spaces stay."""
    for character in '/\\:|"!?<>*':
        name = name.replace(character, replace_with)
    return name


def switch_to_asset_workspace():
    if "Asset" in bpy.data.workspaces:
        bpy.context.window.workspace = bpy.data.workspaces["Asset"]


def open_empty_file():
    """Start a file without the camera, cube and light of the startup file."""
    bpy.ops.wm.read_homefile(use_empty=True)


def create_new_file_and_set_as_current(filepath, should_switch_to_asset_workspace=False):
    filepath = sanitize_filepath(str(filepath))
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(app_template="")
    if should_switch_to_asset_workspace:
        bpy.app.timers.register(switch_to_asset_workspace, first_interval=0.001)
    save_file_as(str(filepath))
    return filepath


def get_backup_path(filepath):
    return filepath + "1"


def has_backup(filepath):
    backup = get_backup_path(filepath)
    return os.path.exists(backup)


def remove_backup_file_if_it_exists(filepath):
    if has_backup(filepath):
        backup = get_backup_path(filepath)
        try:
            os.remove(backup)
        except FileNotFoundError:
            pass
        else:
            Logger.display("Removed backup " + backup)


def save_file(remove_backup=False, filepath=None):
    if filepath is None:
        filepath = bpy.data.filepath
    had_backup = has_backup(filepath)
    bpy.ops.wm.save_mainfile(compress=get_preferences().save_compress)
    # Only the backup made by this save: an older one belongs to the user
    if remove_backup and not had_backup:
        remove_backup_file_if_it_exists(filepath)


def save_file_as(filepath: str, remove_backup=False):
    if not filepath:
        return
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    had_backup = has_backup(filepath)
    bpy.ops.wm.save_as_mainfile(filepath=str(filepath), compress=get_preferences().save_compress)
    if remove_backup and not had_backup:
        remove_backup_file_if_it_exists(filepath)
