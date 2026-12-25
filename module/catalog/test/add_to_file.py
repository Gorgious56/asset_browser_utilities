# Regression guard for: catalogs added one after the other ended up on the same line
# Structural cause: fixed at module/catalog/tool.py::CatalogsHelper.add_catalog_to_catalog_file
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def test_each_added_catalog_gets_its_own_line(filepath):
    helper = CatalogsHelper(Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / CatalogsHelper.CATALOGS_FILENAME)
    helper.create_catalog_file()
    # A file edited by hand may not end with a newline
    with open(helper.catalog_filepath, "a") as catalog_file:
        catalog_file.write("uuid0:zero:zero")

    helper.add_catalog_to_catalog_file("uuid1", "one", "one")
    helper.add_catalog_to_catalog_file("uuid2", "two", "two")

    assert list(helper.iterate_over_catalogs()) == ["uuid0:zero:zero", "uuid1:one:one", "uuid2:two:two"]
