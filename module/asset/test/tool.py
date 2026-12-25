import bpy

from asset_browser_utilities.module.asset.tool import is_asset


def all_ids():
    return set(bpy.data.user_map())


def assert_that_id_is_not_an_asset(_id):
    assert not is_asset(_id), f"'{repr(_id)}' should NOT be an asset."


def _add_material_asset(name, roughness):
    material = bpy.data.materials.new(name)
    material.asset_mark()
    material.roughness = roughness
    return material


def _add_user_of(material):
    mesh = bpy.data.meshes.new(f"user of {material.name}")
    mesh.use_fake_user = True  # Saved even though no object uses it
    mesh.materials.append(material)
    return mesh.name


def roughness_of(mesh_name):
    return round(bpy.data.meshes[mesh_name].materials[0].roughness, 2)


def save_with_materials(folder, name, *materials):
    """Save a new file holding the given (name, roughness) material assets, each one used by a mesh."""
    bpy.ops.wm.read_homefile(use_empty=True)
    users = [_add_user_of(_add_material_asset(*material)) for material in materials]
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / name))
    return users
