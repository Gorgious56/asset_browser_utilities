from bpy.types import Menu
from ...core.ui.menu.operators import ABUOperatorsMenu


class ABU_MT_author(Menu, ABUOperatorsMenu):
    bl_label = "Author"
    ops_cmd = [
        ("abu.author_set", "Set", "ADD"),
    ]
