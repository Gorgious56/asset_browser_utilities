# Regression guard for: Blender does not copy the texts of a list built by Python, which turned into random characters
# Structural cause: fixed at core/tool.py::keep_strings
import ast
from pathlib import Path

from asset_browser_utilities.core.tool import keep_strings

PACKAGE_FOLDER = Path(__file__).resolve().parents[2]


def _unprotected_lists(source):
    """Lines of the EnumProperty whose items are built by a function that does not keep its strings."""
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or getattr(node.func, "attr", getattr(node.func, "id", "")) != "EnumProperty":
            continue
        for keyword in node.keywords:
            if keyword.arg != "items":
                continue
            # A function given by its name, or a lambda. Anything else is built once, and kept by the module
            if isinstance(keyword.value, (ast.Name, ast.Attribute, ast.Lambda)):
                yield node.lineno


def test_every_dynamic_list_keeps_its_strings(filepath):
    canary = "a = EnumProperty(items=get_things)\nb = EnumProperty(items=keep_strings(get_things))"
    assert list(_unprotected_lists(canary)) == [1]

    unprotected = [
        f"{path.relative_to(PACKAGE_FOLDER)}:{line}"
        for path in PACKAGE_FOLDER.rglob("*.py")
        for line in _unprotected_lists(path.read_text(encoding="utf-8"))
    ]
    assert not unprotected, unprotected


def test_the_same_text_stays_the_same_object(filepath):
    get_items = keep_strings(lambda self, context: [("".join(("cha", "ise")), "Chaise", "")])

    assert get_items(None, None)[0][0] is get_items(None, None)[0][0]
