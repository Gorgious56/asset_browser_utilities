from asset_browser_utilities.module.tag.tool import (
    ensure_asset_has_uuid_tag,
    get_uuid_from_tag,
)


def ensure_asset_uuid(asset, uuid=None):
    """Return the uuid of an asset, which gets "uuid", or a new one, if it has none."""
    tag = ensure_asset_has_uuid_tag(asset, uuid)
    return get_uuid_from_tag(tag)
