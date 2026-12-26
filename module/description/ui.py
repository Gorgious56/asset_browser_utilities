from bpy.types import Menu
from ...core.ui.menu.operators import ABUOperatorsMenu


class ABU_MT_description(Menu, ABUOperatorsMenu):
    bl_label = "Description"
    ops_cmd = [
        ("abu.description_set", "Set", "ADD"),
        ("abu.description_query_from_file", "Query From File", "CURRENT_FILE"),
    ]
