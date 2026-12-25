# Regression guard for: Import deleted the local data-block of the same name
# Structural cause: fixed at module/asset/import_/operator.py::AssetImportOperatorProperties
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.module.asset.import_.operator import AssetImportOperatorProperties
from asset_browser_utilities.module.asset.prop import SelectedAssetRepresentations
from asset_browser_utilities.module.asset.test.tool import roughness_of, save_with_materials


def test_importing_the_selection_keeps_the_local_material_of_the_same_name(filepath):
    folder = Path(tempfile.mkdtemp(dir=bpy.app.tempdir))
    save_with_materials(folder, "library.blend", ("Wood", 0.9))
    wood_user = save_with_materials(folder, "work.blend", ("Wood", 0.1))[0]
    selection = get_from_cache(SelectedAssetRepresentations)
    selection.init()
    representation = selection.assets.add()
    representation.name = "Wood"
    representation.id_type = "MATERIAL"
    representation.full_library_path = str(folder / "library.blend")
    representation.is_local = False
    op_props = get_from_cache(AssetImportOperatorProperties)
    op_props.source = "Asset Browser Selection"
    op_props.link_type = "Append"

    op_props.run_in_file()

    assert roughness_of(wood_user) == 0.1
