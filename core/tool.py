from collections import ChainMap
import random
import re
import uuid
from .prop import ALPHABET
from .log.logger import Logger


def copy_property_group(source, target, keep_untouched_groups=False):
    """Make a property group, and the ones it contains, hold what "source" holds.

    A value that was never set on "source" goes back to its default on "target".
    With "keep_untouched_groups", a group in which "source" holds nothing keeps what "target" has.
    A class names in NOT_COPIED what belongs to the dialog that is open rather than to the user's choices.
    """
    excluded = getattr(source, "NOT_COPIED", ())
    for prop in source.bl_rna.properties:
        name = prop.identifier
        if name == "rna_type" or name in excluded:
            continue
        if prop.type == "POINTER":
            group = getattr(source, name)
            if not keep_untouched_groups or _holds_a_value(property_group_to_dict(group)):
                copy_property_group(group, getattr(target, name))
        elif prop.type == "COLLECTION":
            _copy_collection(getattr(source, name), getattr(target, name))
        elif not source.is_property_set(name):
            target.property_unset(name)
        else:
            _copy_value(prop, source, target)


def _holds_a_value(values):
    """Whether what property_group_to_dict returned holds anything that was set."""
    if isinstance(values, dict):
        return any(_holds_a_value(value) for value in values.values())
    if isinstance(values, list):
        return any(_holds_a_value(value) if isinstance(value, dict) else True for value in values)
    return True


def _is_choice_gone(prop, value):
    """A dynamic list that no longer has the chosen item reads as an empty text."""
    return prop.type == "ENUM" and not value and not prop.is_enum_flag


def _copy_collection(source, target):
    # The collections of the settings are fixed sets of slots, filled in "init": the target never loses any
    while len(target) < len(source):
        target.add()
    for index, item in enumerate(target):
        if index < len(source):
            copy_property_group(source[index], item)
        else:
            for prop in item.bl_rna.properties:
                if prop.identifier != "rna_type":
                    item.property_unset(prop.identifier)


def _copy_value(prop, source, target):
    name = prop.identifier
    value = getattr(source, name)
    try:
        if _is_choice_gone(prop, value):
            raise TypeError
        setattr(target, name, value)
    except TypeError:
        target.property_unset(name)
        Logger.display(f"The saved choice of '{name}' is not available here")


_KEPT_STRINGS = {}


def keep_strings(get_items):
    """For the "items" of an EnumProperty that are built by a function.

    Blender does not copy these strings: without a reference held by Python they turn into random characters, or crash.
    """

    # Blender counts the parameters: they have to stay these two
    def get_items_and_keep_their_strings(self, context):
        return [
            tuple(_KEPT_STRINGS.setdefault(v, v) if isinstance(v, str) else v for v in item)
            for item in get_items(self, context)
        ]

    return get_items_and_keep_their_strings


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
            if _is_choice_gone(prop, value):
                continue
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


def name_without_duplicate_suffix(name):
    """"Wood.001" gives "Wood", the number Blender adds to a name already taken. Other names are unchanged."""
    return re.sub(r"\.[0-9]+$", "", name)


def generate_uuid(length=12):
    return uuid.uuid4()
    return "".join(random.choices(ALPHABET, k=length))


def all_annotations(cls) -> ChainMap:
    """Returns a dictionary-like ChainMap that includes annotations for all
    attributes defined in cls or inherited from superclasses."""
    return ChainMap(*(c.__annotations__ for c in cls.__mro__ if "__annotations__" in c.__dict__))
