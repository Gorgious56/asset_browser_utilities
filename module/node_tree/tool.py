from asset_browser_utilities.core.tool import name_without_duplicate_suffix
from asset_browser_utilities.module.material.tool import get_all_materials_used_by_assets
import bpy
from asset_browser_utilities.core.log.logger import Logger


def search_node_tree_names(self, context, edit_text):
    if getattr(self, "mode", None) == "Trailing Numbers":
        names = get_node_tree_names_with_duplicates(self.tree_type)
    else:
        names = get_node_tree_names(self.tree_type)
    return [name for name in names if edit_text.lower() in name.lower()]


def get_all_node_trees_by_type(tree_type):
    return [n_g for n_g in bpy.data.node_groups if n_g.type == tree_type]


def get_node_tree_names(tree_type):
    return sorted(node_tree.name for node_tree in get_all_node_trees_by_type(tree_type))


def get_node_tree_names_with_duplicates(tree_type):
    all_node_trees = set(m.name for m in get_all_node_trees_by_type(tree_type))
    duplicate_trees = set()
    for tree_name in all_node_trees:
        base_name = name_without_duplicate_suffix(tree_name)
        if base_name != tree_name and base_name in all_node_trees:
            duplicate_trees.add(base_name)
    duplicate_trees.discard("Geometry Nodes")  # We don't want to overwrite plain old node trees. Rename them !
    return sorted(duplicate_trees)


def replace_node_group_in_node_tree(node_tree, group_names_old, group_new):
    for node in node_tree.nodes:
        if not node.type == "GROUP":
            continue
        if node.node_tree.name in group_names_old:
            old_name = node.node_tree.name
            node.node_tree = group_new
            Logger.display(
                f"'{repr(bpy.data.node_groups[old_name])}' replaced by '{repr(group_new)}' in {repr(node_tree)}"
            )


def get_compatible_node_trees(tree_type, assets):
    if tree_type == "SHADER":
        for material in set(get_all_materials_used_by_assets(assets)):
            if not material.use_nodes:
                continue
            yield material.node_tree
    elif tree_type == "COMPOSITING":
        for scene in bpy.data.scenes:
            if not scene.use_nodes:
                continue
            yield scene.node_tree
    elif tree_type == "GEOMETRY":
        for asset in assets:
            if isinstance(asset, bpy.types.GeometryNodeTree):
                yield asset
