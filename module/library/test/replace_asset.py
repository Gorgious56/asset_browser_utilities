# Regression guard for: Update removed an asset from its users when its new version had another name
# Structural cause: fixed at module/library/link/tool.py::replace_with_asset_dummy
import tempfile
from pathlib import Path
from types import SimpleNamespace

import bpy

from asset_browser_utilities.module.asset.test.append import _roughness_of, _save
from asset_browser_utilities.module.library.link.tool import replace_with_asset_dummy


def test_replacing_an_asset_with_a_renamed_one_gives_it_to_the_users_of_the_old_one(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    _save(folder, "library.blend", ("Oak", 0.9))
    wood_user = _save(folder, "work.blend", ("Wood", 0.1))[0]
    new_version = SimpleNamespace(filepath=str(folder / "library.blend"), directory="material", name="Oak")

    replace_with_asset_dummy(new_version, bpy.data.materials["Wood"])

    assert _roughness_of(wood_user) == 0.9
