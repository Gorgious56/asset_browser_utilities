from bpy.types import Menu
from ...core.ui.menu.operators import ABUOperatorsMenu


class ABU_MT_blend(Menu, ABUOperatorsMenu):
    bl_label = "Blend"
    ops_cmd = [
        ("abu.blend_rename", "Rename", "FILE_TEXT"),
    ]
