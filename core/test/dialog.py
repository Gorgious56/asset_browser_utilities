"""Helpers for the tests that open the dialog of an operator."""

from types import SimpleNamespace

from asset_browser_utilities.core.operator.tool import BatchFolderOperator


def open_dialog(operator_class, operator_settings, preset="ABU_DEFAULT", source=""):
    """Open a dialog as the menu does. Blender only calls "invoke" with a window: this stands in for it."""
    dialog = BatchFolderOperator()
    dialog.source, dialog.preset, dialog.operator_settings = source, preset, operator_settings
    window_manager = SimpleNamespace(
        invoke_props_dialog=lambda operator: {"RUNNING_MODAL"},
        fileselect_add=lambda operator: None,
    )
    context = SimpleNamespace(selected_assets=[], asset=None, window_manager=window_manager)
    operator_class.invoke(dialog, context, None)
    return dialog


def assert_refused(operator, message, **arguments):
    try:
        operator("EXEC_DEFAULT", **arguments)
    except RuntimeError as error:  # How Blender passes an error report to a script
        assert message in str(error), error
    else:
        raise AssertionError("The operator ran")
