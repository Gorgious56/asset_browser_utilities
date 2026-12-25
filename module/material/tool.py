import bpy
import re


def search_material_names(self, context, edit_text):
    return [name for name in get_all_materials_without_trailing_numbers() if edit_text.lower() in name.lower()]


def get_all_materials_without_trailing_numbers():
    all_materials = set(m.name for m in bpy.data.materials)
    duplicate_materials = set()
    for material in bpy.data.materials:
        material_name = material.name
        search = re.search("\.[0-9]+$", material_name)
        if search:
            base_name = material_name[0 : search.start()]
            if base_name in all_materials:
                duplicate_materials.add(material_name[0 : search.start()])
    return sorted(duplicate_materials)


def get_all_materials_used_by_assets(assets):
    for asset in assets:
        if isinstance(asset, bpy.types.Material):
            yield asset
        else:
            if not hasattr(asset, "material_slots"):
                continue
            for m_s in asset.material_slots:
                if m_s.material is None:
                    continue
                yield m_s.material
