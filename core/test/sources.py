# Regression guard for: five regular expressions gave a SyntaxWarning when Blender loaded the add-on
# Structural cause: fixed at core/tool.py::name_without_duplicate_suffix
import warnings
from pathlib import Path


def test_every_module_compiles_without_warning(filepath):
    package = Path(__file__).parents[2]
    for source in package.rglob("*.py"):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            compile(source.read_bytes(), str(source), "exec")
