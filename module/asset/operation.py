from pathlib import Path
from asset_browser_utilities.core.operator.prop import ObjectFilteredOperation
from asset_browser_utilities.core.tool import name_without_duplicate_suffix
import bpy


def remove_trailing_numbers(obj, prop_name):
    name = getattr(obj, prop_name)
    base_name = name_without_duplicate_suffix(name)
    if base_name != name:
        setattr(obj, prop_name, base_name)


def rename(obj, mode, value, value_from, remove_trailing):
    "obj can be any object that has 'name' as an attribute"
    if remove_trailing:
        remove_trailing_numbers(obj, "name")
    if mode == "Prefix":
        obj.name = value + obj.name
    elif mode == "Set":
        obj.name = value
    elif mode == "Suffix":
        obj.name = obj.name + value
    elif mode == "Replace" and value_from:  # Replacing nothing would insert the value between all letters
        obj.name = obj.name.replace(value_from, value)
    elif mode == "Blend Name":
        obj.name = Path(bpy.data.filepath).stem


def rename_each_once(assets_and_targets, mode, value, value_from, same_as_asset, renamed=None):
    """Rename the data-block of each asset. One that several assets share is only renamed once.

    "renamed" carries the data-blocks already done, when the assets are handled in several calls.
    """
    renamed = set() if renamed is None else renamed
    for asset, target in assets_and_targets:
        if target is None or target in renamed:
            continue
        renamed.add(target)
        if same_as_asset:
            rename(target, "Set", asset.name, "", False)
        else:
            rename(target, mode, value, value_from, False)


def get_material(asset, slot):
    """The material the object shows in this slot, whether the slot is linked to the object or to its data."""
    slots = getattr(asset, "material_slots", None)
    if slots is None or not 0 <= slot < len(slots):
        return None
    return slots[slot].material


def draw_rename_fields(layout, operation_pg):
    layout.prop(operation_pg, "enum_value", text="Mode")
    if operation_pg.enum_value == "Blend Name":
        return
    if operation_pg.enum_value == "Replace":
        layout.prop(operation_pg, "string_value_2", text="Replace")
        layout.prop(operation_pg, "string_value", text="With")
    else:
        layout.prop(operation_pg, "string_value")


def get_enum_items():
    return (
        ("Set",) * 3,
        ("Prefix",) * 3,
        ("Replace",) * 3,
        ("Suffix",) * 3,
        ("Blend Name",) * 3,
    )


class RenameAssetOperation:
    MAPPING = "RENAME_ASSET"
    LABEL = "Rename Asset"
    DESCRIPTION = "Rename Asset"
    OPERATION = lambda assets, mode, value, value_from: [rename(a, mode, value, value_from, False) for a in assets]
    ATTRIBUTES = ("enum_value", "string_value", "string_value_2")

    @staticmethod
    def get_enum_items():
        return get_enum_items()

    @staticmethod
    def draw(layout, operation_pg):
        draw_rename_fields(layout, operation_pg)


class RenameDataOperation(ObjectFilteredOperation):
    MAPPING = "RENAME_DATA"
    LABEL = "Rename Object's Data"
    DESCRIPTION = "Rename Object's Data"
    OPERATION = lambda assets, mode, value, value_from, same_as_asset, renamed=None: rename_each_once(
        ((a, getattr(a, "data", None)) for a in assets), mode, value, value_from, same_as_asset, renamed
    )
    RENAMES_SHARED_DATA = True
    ATTRIBUTES = ("enum_value", "string_value", "string_value_2", "bool_value")

    @staticmethod
    def get_enum_items():
        return get_enum_items()

    @staticmethod
    def draw(layout, operation_pg):
        layout.prop(operation_pg, "bool_value", text="Same as Asset ?")
        if not operation_pg.bool_value:
            draw_rename_fields(layout, operation_pg)


class RenameMaterialOperation(ObjectFilteredOperation):
    MAPPING = "RENAME_MATERIAL"
    LABEL = "Rename Object's Material"
    DESCRIPTION = "Rename Object's Material"
    OPERATION = lambda assets, mode, value, value_from, same_as_asset, slot, renamed=None: rename_each_once(
        ((a, get_material(a, slot)) for a in assets), mode, value, value_from, same_as_asset, renamed
    )
    RENAMES_SHARED_DATA = True
    ATTRIBUTES = ("enum_value", "string_value", "string_value_2", "bool_value", "int_value")

    @staticmethod
    def get_enum_items():
        return get_enum_items()

    @staticmethod
    def draw(layout, operation_pg):
        layout.prop(operation_pg, "int_value", text="Slot")
        layout.prop(operation_pg, "bool_value", text="Same as Asset ?")
        if not operation_pg.bool_value:
            draw_rename_fields(layout, operation_pg)
