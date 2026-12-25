# Regression guard for: Export stopped with an error, its settings lacked a method every batch calls
# Structural cause: fixed at module/asset/export/operator.py::AssetExportOperatorProperties
from asset_browser_utilities.core.cache.prop import Cache
from asset_browser_utilities.core.operator.tool import BaseOperatorProps


def test_the_settings_of_every_operator_can_be_run_by_a_batch(filepath):
    classes = [cls for group in Cache._GROUPS.values() for cls in group]

    assert classes
    assert [cls.__name__ for cls in classes if not issubclass(cls, BaseOperatorProps)] == []
