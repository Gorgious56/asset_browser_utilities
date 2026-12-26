import bpy
from asset_browser_utilities.core.tool import name_without_duplicate_suffix


def search_material_names(self, context, edit_text):
    return [name for name in get_all_materials_without_trailing_numbers() if edit_text.lower() in name.lower()]


def get_all_materials_without_trailing_numbers():
    all_materials = set(m.name for m in bpy.data.materials)
    duplicate_materials = set()
    for material in bpy.data.materials:
        base_name = name_without_duplicate_suffix(material.name)
        if base_name != material.name and base_name in all_materials:
            duplicate_materials.add(base_name)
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
