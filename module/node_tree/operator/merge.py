import re

import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, EnumProperty, BoolProperty, StringProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.node_tree.tool import (
    get_all_node_trees_by_type,
    get_node_tree_names,
    get_node_tree_names_with_duplicates,
    search_node_tree_names,
)


class NodeTreeMergeOperatorProperties(PropertyGroup, BaseOperatorProps):
    mode: EnumProperty(
        name="Mode", items=(("Trailing Numbers", "Trailing Numbers", "Trailing Numbers", "LINENUMBERS_ON", 0),)
    )
    tree_type: EnumProperty(
        name="Type",
        items=(
            ("SHADER", "Shader", "", "NODE_MATERIAL", 1),
            # ("TEXTURE", "Texture", "", "TEXTURE", 2),
            ("COMPOSITING", "Compositing", "", "NODE_COMPOSITING", 4),
            ("GEOMETRY", "Geometry Nodes", "", "OUTLINER_DATA_MESH", 8),
        ),
        default="SHADER",
    )
    execute_all: BoolProperty(name="Merge all duplicate node trees", default=False)
    # A name, not an enum: enums are stored as a position in a list that differs from one file to another
    node_tree_name: StringProperty(name="Base Node Tree", search=search_node_tree_names)

    def draw(self, layout, context=None):
        box = layout.box()
        box.label(text="Merge Node Trees")
        box.prop(self, "tree_type")
        box.prop(self, "mode")
        box.prop(self, "execute_all")
        if not self.execute_all:
            box.prop(self, "node_tree_name")

    def run_in_file(self, attributes=None):
        if self.execute_all:
            node_trees_to_keep = [
                bpy.data.node_groups[name] for name in get_node_tree_names_with_duplicates(self.tree_type)
            ]
        else:
            node_tree = bpy.data.node_groups.get(self.node_tree_name)
            node_trees_to_keep = [node_tree] if node_tree is not None and node_tree.type == self.tree_type else []
            if not node_trees_to_keep:
                Logger.display(f"No node tree named '{self.node_tree_name}' in this file")
        node_trees_to_name = [m.name for m in node_trees_to_keep]
        changed = False

        if self.mode == "Trailing Numbers":
            for node_tree_to_keep in node_trees_to_keep:
                node_trees_to_override = set()
                for node_tree in get_all_node_trees_by_type(self.tree_type):
                    node_tree_name = node_tree.name
                    if node_tree_name in node_trees_to_name:
                        continue
                    search = re.search("\.[0-9]+$", node_tree_name)
                    if search and node_tree_name[0 : search.start()] == node_tree_to_keep.name:
                        node_trees_to_override.add(node_tree)
                for node_tree_to_override in node_trees_to_override:
                    node_tree_to_override.user_remap(node_tree_to_keep)
                    Logger.display(f"Replaced {repr(node_tree_to_override)} with {repr(node_tree_to_keep)}")
                    changed = True
        return changed


class ABU_OT_node_tree_merge(Operator, BatchFolderOperator):
    bl_idname = "abu.node_tree_merge"
    bl_label = "Merge Node Trees"
    bl_description = "Merge node Trees finishing with .001, .002 etc with base material"

    operator_settings: PointerProperty(type=NodeTreeMergeOperatorProperties)

    def invoke(self, context, event):
        return self._invoke_without_asset_filters(context)

    def get_refusal(self):
        op_props = get_from_cache(NodeTreeMergeOperatorProperties)
        if not op_props.execute_all:
            name = op_props.node_tree_name
            if not name:
                return "Choose a base node tree first"
            if self.runs_in_current_file() and name not in get_node_tree_names(op_props.tree_type):
                return f"No node tree named '{name}' in this file"
        return super().get_refusal()
