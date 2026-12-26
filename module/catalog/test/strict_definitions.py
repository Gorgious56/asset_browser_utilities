# Regression guard for: a name with a colon broke every later catalog list, a line without a simple name too, and Move To
# Catalog > New failed without a definition file
# Structural cause: fixed at module/catalog/tool.py::CatalogsHelper
import tempfile
from pathlib import Path

import bpy

from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.catalog.operator.move_to import CatalogMoveOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper


def _new_helper():
    helper = CatalogsHelper(Path(tempfile.mkdtemp(dir=bpy.app.tempdir)) / CatalogsHelper.CATALOGS_FILENAME)
    helper.create_catalog_file()
    return helper


def test_a_colon_in_a_name_does_not_break_the_definition_file(filepath):
    helper = _new_helper()

    uuid = helper.ensure_or_create_catalog_definition("Wood: dark")

    assert helper.catalog_info_from_uuid(uuid) == (uuid, "Wood- dark", "Wood- dark")
    assert helper.ensure_or_create_catalog_definition("Wood: dark") == uuid


def test_a_line_without_a_simple_name_is_read(filepath):
    helper = _new_helper()
    with open(helper.catalog_filepath, "a", encoding="utf-8") as catalog_file:
        catalog_file.write("uuid1:furniture/chaises élégantes\n")

    assert helper.catalog_info_from_uuid("uuid1") == (
        "uuid1",
        "furniture/chaises élégantes",
        "furniture-chaises élégantes",
    )


def test_moving_to_a_new_catalog_creates_the_definition_file(filepath):
    test_op = TestOperator(filepath, CatalogMoveOperatorProperties, filter_assets=True)
    definition_file = Path(bpy.data.filepath).parent / CatalogsHelper.CATALOGS_FILENAME
    definition_file.unlink()
    test_op.op_props.mode = "New"
    test_op.op_props.catalog_name = "Chairs"

    test_op.execute()

    assert [line.split(":")[1] for line in CatalogsHelper(definition_file).iterate_over_catalogs()] == ["Chairs"]


def test_only_one_process_at_a_time_writes_new_definitions(filepath):
    op_props = TestOperator(filepath, CatalogMoveOperatorProperties).op_props

    op_props.mode = "Asset name"
    assert op_props.max_processes == 1
    op_props.mode = "Existing"
    assert op_props.max_processes is None
