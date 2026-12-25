# Regression guard for: Import deleted the local data-block of the same name
# Structural cause: fixed at core/library/tool.py::append_asset
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.library.tool import NameConflict, append_asset
from asset_browser_utilities.module.asset.test.append import _roughness_of, _save


def test_importing_a_material_keeps_the_local_one_of_the_same_name(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder, "library.blend", ("Wood", 0.9))
    wood_user = _save(folder, "work.blend", ("Wood", 0.1))[0]

    imported = append_asset(str(folder / "library.blend"), "material", "Wood", on_conflict=NameConflict.KEEP_BOTH)

    assert _roughness_of(wood_user) == 0.1
    assert (imported.name, round(imported.roughness, 2)) == ("Wood.001", 0.9)
