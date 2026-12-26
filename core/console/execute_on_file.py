"""Script run by the Blender that a batch starts for each file."""

import importlib
import sys
from pathlib import Path

import addon_utils
import bpy


def ensure_addon_is_enabled(package, repository_folder):
    # Blender may only write its preferences when it quits: what is set up in the interface can be missing here
    if package in bpy.context.preferences.addons:
        return
    repository = package.split(".")[1]  # "bl_ext.<repository>.<add-on>"
    repositories = bpy.context.preferences.extensions.repos
    if all(known.module != repository for known in repositories):
        repositories.new(name=repository, module=repository, custom_directory=str(repository_folder))
    addon_utils.enable(package, default_set=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    package = arguments[arguments.index("--addon") + 1]
    # Not resolved: the folder of the add-on can be a link inside the repository
    ensure_addon_is_enabled(package, Path(__file__).parents[3])
    importlib.import_module(f"{package}.core.console.command_line_execute_base").CommandLineExecuteBase().run()
