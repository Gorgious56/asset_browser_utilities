import bpy.app.timers
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, BoolProperty, EnumProperty, CollectionProperty, IntProperty

from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.tool import copy_simple_property_group
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.custom_operation.prop import OperationSetting
from asset_browser_utilities.module.custom_operation.tool import update_operations_amount
from asset_browser_utilities.module.custom_operation.static import OPERATION_MAPPING, NONE_OPERATION


class OperationCustomOperatorProperties(PropertyGroup, BaseOperatorProps):
    MAX_OPS = 15

    operate_in_batches: BoolProperty(
        default=True,
        name="Operate in Batches",
        description="Check this to apply the first operation to all assets, then the second operation, etc. \
If unchecked, each operation is applied to the first asset, \
then each operation is applied to the second asset, etc.",
    )  # type: ignore
    operation_internal: EnumProperty(
        items=(
            ("NONE",) * 3,
            ("+",) * 3,
            ("-",) * 3,
        ),
        get=lambda self: 0,  # Always "NONE": the + and - buttons only trigger the setter
        set=update_operations_amount,
    )  # type: ignore
    shown_ops: IntProperty(default=1, min=1)  # type: ignore
    operations: CollectionProperty(type=OperationSetting)  # type: ignore

    def draw(self, layout, context=None):
        box = layout.box()
        box.prop(self, "operate_in_batches")
        row = box.row(align=True)
        if self.operations:
            row.prop_enum(self, "operation_internal", value="+", icon="ADD", text="")
            remove_row = row.row()
            remove_row.prop_enum(self, "operation_internal", value="-", icon="REMOVE", text="")
            remove_row.enabled = self.shown_ops > 1
            for i in range(self.shown_ops):
                operation_pg = self.operations[i]
                op_box = box.box()
                op_box.prop(operation_pg, "type")
                operation_cls = OPERATION_MAPPING.get(operation_pg.type)
                if operation_cls and not isinstance(operation_cls, NONE_OPERATION):
                    if hasattr(operation_cls, "draw"):
                        operation_cls.draw(op_box, operation_pg)
                        continue
                    elif hasattr(operation_cls, "ATTRIBUTE"):
                        attributes = [operation_cls.ATTRIBUTE]
                        attributes_names = (
                            [operation_cls.ATTRIBUTE_NAME] if hasattr(operation_cls, "ATTRIBUTE_NAME") else [None]
                        )
                    elif hasattr(operation_cls, "ATTRIBUTES"):
                        attributes = operation_cls.ATTRIBUTES
                        attributes_names = operation_cls.ATTRIBUTES_NAMES
                    else:
                        continue
                    for attr, name in zip(attributes, attributes_names):
                        if name is not None:
                            op_box.prop(operation_pg, attr, text=name)
                        else:
                            op_box.prop(operation_pg, attr)
        else:
            row.prop_enum(self, "operation_internal", value="-", icon="ADD", text="")

    def ensure_operations_amount(self):
        while len(self.operations) < self.MAX_OPS:
            self.operations.add()

    def init(self, from_current_file=False):
        self.ensure_operations_amount()

    def copy_from(self, source):
        copy_simple_property_group(source, self)
        self.operations.clear()
        for op in source.operations:
            new_op = self.operations.add()
            copy_simple_property_group(op, new_op)

    def run_in_file(self, attributes=None):
        assets = self.get_assets()
        chosen = [
            (operation_cls, setting, set())  # The set: what a renaming operation has already done
            for setting in list(self.operations)[: self.shown_ops]
            if (operation_cls := OPERATION_MAPPING.get(setting.type)) not in (None, NONE_OPERATION)
        ]
        if not assets or not chosen:
            return False
        groups = [assets] if self.operate_in_batches else [[asset] for asset in assets]
        for group in groups:
            for operation_cls, setting, renamed in chosen:
                apply_operation(operation_cls, setting, group, renamed)
        return True


def apply_operation(operation_cls, setting, assets, renamed):
    if hasattr(operation_cls, "ATTRIBUTE"):
        names = (operation_cls.ATTRIBUTE,)
    else:
        names = getattr(operation_cls, "ATTRIBUTES", ())
    state = {"renamed": renamed} if getattr(operation_cls, "RENAMES_SHARED_DATA", False) else {}
    operation_cls.OPERATION(assets, *(getattr(setting, name) for name in names), **state)
    Logger.display(f"Successfully Done '{operation_cls.LABEL}' to assets : {list(assets)}")


class ABU_OT_operation_custom(Operator, BatchFolderOperator):
    bl_idname = "abu.operation_custom"
    bl_label = "Execute Custom Operations"
    bl_options = {"REGISTER", "UNDO"}

    operator_settings: PointerProperty(type=OperationCustomOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True)
