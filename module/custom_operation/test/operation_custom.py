from asset_browser_utilities.core.test.prop import TestOperator
from asset_browser_utilities.module.custom_operation.operator.operation_custom import (
    OperationCustomOperatorProperties,
)


def test_plus_and_minus_buttons_change_the_number_of_operations(filepath):
    op_props = TestOperator(filepath, OperationCustomOperatorProperties).op_props
    before = op_props.shown_ops

    op_props.operation_internal = "+"
    assert op_props.shown_ops == before + 1
    op_props.operation_internal = "-"
    assert op_props.shown_ops == before
