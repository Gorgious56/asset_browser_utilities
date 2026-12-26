from asset_browser_utilities.module.material.tool import get_all_materials_used_by_assets
import bpy


INTERVAL_PREVIEW = 0.05


def ensure_diffuse_texture_is_selected(asset):
    """Make the texture of the color the active node of each material, so that the preview shows it."""
    for material in get_all_materials_used_by_assets([asset]):
        if not material.use_nodes:
            continue
        nodes = material.node_tree.nodes
        output_node = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
        if output_node is None or not output_node.inputs["Surface"].links:
            continue
        shader_inputs = output_node.inputs["Surface"].links[0].from_node.inputs
        color = shader_inputs.get("Base Color") or shader_inputs.get("Color")
        if color is not None and color.links:
            nodes.active = color.links[0].from_node


def can_preview_be_generated(asset):
    if isinstance(
        asset,
        (
            bpy.types.Action,
            bpy.types.Brush,
            bpy.types.Collection,
            bpy.types.ShaderNodeTree,
            bpy.types.Light,
            bpy.types.Material,
            # bpy.types.Scene,
            bpy.types.Screen,
            bpy.types.Texture,
            bpy.types.World,
        ),
    ):
        return True
    elif isinstance(asset, bpy.types.Object):
        if asset.type in ("MESH", "FONT", "LIGHT", "GREASEPENCIL", "SURFACE", "META"):
            if asset.type == "MESH" and len(asset.data.polygons) == 0:
                return False
            return True
    elif isinstance(asset, bpy.types.Image):
        return bool(asset.pixels)
    return False


def create_image(name, width, height, alpha=True):
    img = bpy.data.images.new(name=name, width=width, height=height, alpha=alpha)
    return img


def sanitize_file_name(name):
    for character in '/\\:|"!?<>*':
        name = name.replace(character, "_")
    return name
