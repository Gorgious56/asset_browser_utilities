"""Check that the add-on can be enabled, used and disabled by the running Blender version.

Usage: blender --background --factory-startup --python core/test/enable.py
The repository folder must be named "asset_browser_utilities".
"""

import sys
from pathlib import Path

PACKAGE = "asset_browser_utilities"


def check_add_and_remove_buttons(props, button, counter):
    """The "+" and "-" buttons are enum items: assigning one runs its setter."""
    before = getattr(props, counter)
    setattr(props, button, "+")
    assert getattr(props, counter) == before + 1, f"'+' should increment {counter}"
    setattr(props, button, "-")
    assert getattr(props, counter) == before, f"'-' should decrement {counter}"
    assert getattr(props, button) == "NONE", f"{button} should never look pressed"


def main():
    import addon_utils

    # Same path as the "enable" checkbox of the preferences. Returns None if register() fails.
    assert addon_utils.enable(PACKAGE, default_set=True), "The add-on could not be enabled"

    from asset_browser_utilities.core.cache.tool import get_from_cache
    from asset_browser_utilities.module.custom_operation.operator.operation_custom import (
        OperationCustomOperatorProperties,
    )
    from asset_browser_utilities.module.tag.tool import TagAddOrRemoveOperatorProperties

    tags = get_from_cache(TagAddOrRemoveOperatorProperties)
    tags.init()
    check_add_and_remove_buttons(tags.tag_collection, "tag_internal", "shown_tags")
    operations = get_from_cache(OperationCustomOperatorProperties)
    check_add_and_remove_buttons(operations, "operation_internal", "shown_ops")

    errors = []
    addon_utils.disable(PACKAGE, default_set=True, handle_error=errors.append)
    assert not errors, f"The add-on could not be disabled: {errors}"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    try:
        import bpy

        main()
    except Exception as e:
        # Blender exits with 0 after a script error
        print(f"FAILED on Blender {bpy.app.version_string}: {e!r}")
        sys.exit(1)
    print(f"OK on Blender {bpy.app.version_string}")
