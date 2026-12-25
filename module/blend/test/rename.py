# Regression guard for: Rename stopped with an error
# Structural cause: fixed at module/blend/operator/rename.py::ABU_OT_blend_rename.process_selected_files
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.blend.operator.rename import BlendRenameOperatorProperties


def test_files_take_the_name_of_their_folder_without_overwriting_any(filepath):
    TestOperator(filepath, BlendRenameOperatorProperties)
    get_from_cache(LibraryExportSettings).source = LibraryType.FolderExternal.value
    root = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    names = ["chair/model.blend", "table/one.blend", "table/two.blend", "lamp/lamp.blend", "lamp/old.blend"]
    for name in names:
        (root / name).parent.mkdir(exist_ok=True)
        (root / name).write_text(name)

    (root / "sofa").mkdir()
    (root / "sofa" / "sofa.blend").write_text("sofa")
    (root / "sofa" / "link.blend").symlink_to("sofa.blend")  # Renaming it over its target would lose the data

    bpy.ops.abu.blend_rename("EXEC_DEFAULT", directory=str(root))

    contents = {file.relative_to(root).as_posix(): file.read_text() for file in root.rglob("*.blend")}
    assert contents == {
        "chair/chair.blend": "chair/model.blend",
        "table/one.blend": "table/one.blend",
        "table/two.blend": "table/two.blend",
        "lamp/lamp.blend": "lamp/lamp.blend",
        "lamp/old.blend": "lamp/old.blend",
        "sofa/sofa.blend": "sofa",
        "sofa/link.blend": "sofa",
    }
