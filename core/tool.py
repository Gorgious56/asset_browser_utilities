from collections import ChainMap
import random
import uuid
from .prop import ALPHABET


def copy_simple_property_group(source, target):
    if not hasattr(source, "__annotations__"):
        return
    for prop_name in source.__annotations__.keys():
        try:
            setattr(target, prop_name, getattr(source, prop_name))
        except (AttributeError, TypeError):
            pass


def property_group_to_dict(group):
    """The values that were set in a property group and in the ones it contains, in a form that json accepts."""
    values = {}
    for prop in group.bl_rna.properties:
        name = prop.identifier
        if name == "rna_type" or prop.is_skip_save:
            continue
        if prop.type == "POINTER":
            values[name] = property_group_to_dict(getattr(group, name))
        elif prop.type == "COLLECTION":
            values[name] = [property_group_to_dict(item) for item in getattr(group, name)]
        elif group.is_property_set(name):
            value = getattr(group, name)
            if prop.type == "ENUM" and not value and not prop.is_enum_flag:
                continue  # The list is dynamic and no longer has the chosen item
            values[name] = list(value) if isinstance(value, set) or getattr(prop, "is_array", False) else value
    return values


def fill_property_group(group, values):
    """Set in a property group the values returned by property_group_to_dict."""
    for name, value in values.items():
        prop = group.bl_rna.properties[name]
        if prop.type == "POINTER":
            fill_property_group(getattr(group, name), value)
        elif prop.type == "COLLECTION":
            collection = getattr(group, name)
            collection.clear()
            for item_values in value:
                fill_property_group(collection.add(), item_values)
        else:
            is_enum_flag = prop.type == "ENUM" and prop.is_enum_flag
            setattr(group, name, set(value) if is_enum_flag else value)


def generate_uuid(length=12):
    return uuid.uuid4()
    return "".join(random.choices(ALPHABET, k=length))


def all_annotations(cls) -> ChainMap:
    """Returns a dictionary-like ChainMap that includes annotations for all
    attributes defined in cls or inherited from superclasses."""
    return ChainMap(*(c.__annotations__ for c in cls.__mro__ if "__annotations__" in c.__dict__))
