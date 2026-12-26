from asset_browser_utilities.core.tool import name_without_duplicate_suffix
import bpy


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
