from bpy.types import PropertyGroup
from bpy.props import BoolProperty, EnumProperty


class FilterAssets(PropertyGroup):
    NOT_COPIED = ("only_assets",)

    only_assets: BoolProperty(default=False)
