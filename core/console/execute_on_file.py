"""Script run by the Blender that a batch starts for each file."""

import sys
from pathlib import Path

import addon_utils
import bpy

PACKAGE = "asset_browser_utilities"


def ensure_addon_is_enabled():
    # Blender may only write its preferences when it quits: the add-on can be enabled in the interface and not here
    if PACKAGE in bpy.context.preferences.addons:
        return
    folder = str(Path(__file__).resolve().parents[3])
    if folder not in sys.path:
        sys.path.append(folder)
    addon_utils.enable(PACKAGE, default_set=True)


if __name__ == "__main__":
    ensure_addon_is_enabled()
    from asset_browser_utilities.core.console.command_line_execute_base import CommandLineExecuteBase

    CommandLineExecuteBase().run()
