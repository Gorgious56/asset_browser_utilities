import bpy

from ....core.test.prop import TestOperator
from ..operator.import_ import PreviewImportOperatorProperties


def test_importing_previews(filepath):
    test_op = TestOperator(filepath, PreviewImportOperatorProperties, filter_assets=True)
    preview = bpy.data.objects["object_mesh_asset"].preview
    preview.image_pixels_float = [0.0] * len(preview.image_pixels_float)

    test_op.execute()

    assert any(bpy.data.objects["object_mesh_asset"].preview.image_pixels_float)
