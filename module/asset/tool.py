import bpy
from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.module.asset.prop import SelectedAssetRepresentations


def ensure_object_is_not_asset(obj):
    obj.asset_clear()


def is_asset(obj):
    return obj.asset_data is not None


def all_assets():
    for d in dir(bpy.data):
        container = getattr(bpy.data, d)
        if "bpy_prop_collection" in str(type(container)):
            for asset in container:
                if is_asset(asset):
                    yield asset.asset_data


def all_assets_container_and_name():
    asset_names = []
    for d in dir(bpy.data):
        container = getattr(bpy.data, d)
        if "bpy_prop_collection" in str(type(container)):
            for asset in container:
                if is_asset(asset):
                    asset_names.append((d, asset.name))
    return asset_names


def get_selected_assets_cache():
    return get_from_cache(SelectedAssetRepresentations)


def get_selected_linked_objects_in_outliner(context=None):
    context = context or bpy.context
    selected_assets = set(context.selected_ids)
    selected_assets.update(context.selected_objects)
    for selected_id in context.selected_ids:
        if hasattr(selected_id, "type") and selected_id.type == "EMPTY" and selected_id.instance_type:
            selected_id = selected_id.instance_collection
        if selected_id and selected_id.library:
            yield selected_id.library.filepath
