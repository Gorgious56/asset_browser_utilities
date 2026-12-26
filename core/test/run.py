"""Enable the add-on, run every test_* function of the "test" packages, then disable it.

Usage: blender --background --factory-startup --python core/test/run.py
The folder that holds this one becomes a local extension repository: it needs no installation.
Exits with 1 if anything fails.
"""

import importlib
import sys
import traceback
from inspect import getmembers, isfunction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = "abu_tests"
PACKAGE = f"bl_ext.{REPOSITORY}.{ROOT.name}"


def import_tests():
    """The add-on does not load its tests."""
    for file in sorted(ROOT.glob("**/test/*.py")):
        if file.stem not in ("__init__", "run"):
            importlib.import_module(".".join((PACKAGE, *file.relative_to(ROOT).with_suffix("").parts)))


def iter_tests():
    for module_name, module in sorted(sys.modules.items()):
        if not module_name.startswith(f"{PACKAGE}.") or ".test." not in module_name:
            continue
        for name, function in getmembers(module, isfunction):
            if name.startswith("test_") and function.__module__ == module_name:
                yield f"{module_name}.{name}", function


def main():
    import bpy  # First: with the standalone bpy module, it makes addon_utils importable
    import addon_utils

    version = bpy.app.version_string
    bpy.context.preferences.extensions.repos.new(name=REPOSITORY, module=REPOSITORY, custom_directory=str(ROOT.parent))
    # Same path as the checkbox of the preferences. Returns None if register() fails.
    if addon_utils.enable(PACKAGE, default_set=True) is None:
        print(f"FAILED on Blender {version}: the add-on could not be enabled")
        return 1

    import_tests()
    source_filepath = Path(__file__).parent / "files" / "source.blend"
    total, failures = 0, []
    for name, test in iter_tests():
        total += 1
        try:
            test(source_filepath)
        except Exception:
            traceback.print_exc()
            failures.append(name)

    addon_utils.disable(PACKAGE, default_set=True, handle_error=lambda e: failures.append(f"disable: {e!r}"))

    for name in failures:
        print(f"FAILED {name}")
    print(f"{total} tests on Blender {version}: {len(failures)} failure(s)")
    return 1 if failures or not total else 0


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        # Blender would exit with 0 after a script error
        traceback.print_exc()
        exit_code = 1
    sys.stdout.flush()
    sys.exit(exit_code)
