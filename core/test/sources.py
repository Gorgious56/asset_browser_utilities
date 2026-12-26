# Regression guard for: five regular expressions gave a SyntaxWarning when Blender loaded the add-on
# Structural cause: fixed at core/tool.py::name_without_duplicate_suffix
import ast
import warnings
from pathlib import Path


def test_every_module_compiles_without_warning(filepath):
    package = Path(__file__).parents[2]
    for source in package.rglob("*.py"):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            compile(source.read_bytes(), str(source), "exec")


def test_the_add_on_never_imports_itself_by_name(filepath):
    """Blender names an extension after its repository: only relative imports work once installed."""
    package = Path(__file__).parents[2]
    for source in package.rglob("*.py"):
        for node in ast.walk(ast.parse(source.read_bytes())):
            if isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [node.module]
            elif isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            else:
                continue
            assert not any(name.split(".")[0] == "asset_browser_utilities" for name in names), source
