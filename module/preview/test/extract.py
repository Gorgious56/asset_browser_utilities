from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.preview.operator.extract import PreviewExtractOperatorProperties


def test_extracting_previews(filepath):
    test_op = TestOperator(filepath, PreviewExtractOperatorProperties, filter_assets=True)
    image_path = Path(bpy.data.filepath).parent / "object_mesh_asset.png"
    assert not image_path.exists()

    test_op.execute()

    image = bpy.data.images.load(str(image_path))
    assert tuple(image.size) == tuple(bpy.data.objects["object_mesh_asset"].preview.image_size)
