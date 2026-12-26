import bpy

from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, EnumProperty, StringProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.prop import EXTERNAL_LIBRARY_TYPES
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.node_tree.tool import search_node_tree_names


class NodeTreeReplaceOperatorProperties(PropertyGroup, BaseOperatorProps):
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
    # Names, not enums: enums are stored as a position in a list that differs from one file to another
    node_tree_old: StringProperty(name="Replace", search=search_node_tree_names)
    node_tree_new: StringProperty(name="With", search=search_node_tree_names)

    def draw(self, layout, context=None):
        box = layout.box()
        box.prop(self, "tree_type")
        box.prop(self, "node_tree_old")
        box.prop(self, "node_tree_new")

    def run_in_file(self, attributes=None):
        node_tree_old = bpy.data.node_groups.get(self.node_tree_old)
        node_tree_new = bpy.data.node_groups.get(self.node_tree_new)
        node_trees = (node_tree_old, node_tree_new)
        if node_tree_old == node_tree_new or any(t is None or t.type != self.tree_type for t in node_trees):
            Logger.display(f"Nothing to replace: '{self.node_tree_old}' with '{self.node_tree_new}'")
            return False
        node_tree_old.user_remap(node_tree_new)
        Logger.display(f"Replaced {repr(node_tree_old)} with {repr(node_tree_new)}")
        return True


class ABU_OT_node_tree_replace(Operator, BatchFolderOperator):
    ui_library = EXTERNAL_LIBRARY_TYPES
    bl_idname = "abu.node_tree_replace"
    bl_label = "Replace Node Trees"
    bl_description = "Replace node tree A with node tree B"

    operator_settings: PointerProperty(type=NodeTreeReplaceOperatorProperties)

    def invoke(self, context, event):
        return self._invoke_without_asset_filters(context)

    def get_refusal(self):
        op_props = get_from_cache(NodeTreeReplaceOperatorProperties)
        if not op_props.node_tree_old or not op_props.node_tree_new:
            return "Choose the two node trees first"
        if op_props.node_tree_old == op_props.node_tree_new:
            return "Choose two different node trees"
        return super().get_refusal()
