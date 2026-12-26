# Regression guard for: operators appeared several times in the preferences, more at each activation
# Structural cause: fixed at core/cache/prop.py::Cache.init and auto_load.py::iter_submodule_names
from asset_browser_utilities import auto_load
from asset_browser_utilities.core.cache.prop import Cache


def test_each_operator_has_one_group_of_settings_however_often_the_add_on_is_turned_on(filepath):
    Cache.init(auto_load.modules)

    classes = [cls for group in Cache._GROUPS.values() for cls in group]

    assert len(classes) == len(set(classes)) > 0


def test_the_tests_are_not_loaded_with_the_add_on(filepath):
    assert not [module.__name__ for module in auto_load.modules if ".test." in module.__name__]
