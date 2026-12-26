from collections import defaultdict

import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, BoolProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import save_file
from asset_browser_utilities.core.filter.container import get_all_assets_in_file
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps
from asset_browser_utilities.core.log.logger import Logger

from asset_browser_utilities.module.library.link.prop import AssetLibraryDummy, identity, identity_of_data_block
from asset_browser_utilities.module.library.link.tool import replace_with_asset_dummy, link_from_asset_dummy


class AssetUpdateOperatorProperties(PropertyGroup, BaseOperatorProps):
    library: PointerProperty(type=AssetLibraryDummy)
    link_back: BoolProperty(
        name="Link Back",
        description="Replace the copy that gave the new version by a link. Its file is saved, even if the filters "
        "left it out",
    )

    def draw(self, layout, context=None):
        layout.prop(self, "link_back", icon="LINKED")

    @property
    def max_processes(self):
        # Linking back writes the file the new version comes from, which another process may be writing too
        return 1 if self.link_back else None

    def filter_files(self, files):
        self.library.populate()  # Here: the library may have been chosen in the dialog
        return [file for file in files if self.library.assets_to_update(str(file))]

    def run_in_file(self, attributes=None):
        pairs = self.library.assets_to_update(bpy.data.filepath)
        pairs_by_identity = {identity(root): (root, copy) for root, copy in pairs}
        updated = []
        for asset in self.get_assets():
            pair = pairs_by_identity.get(identity_of_data_block(asset))
            if pair is None:
                continue
            root, copy = pair
            Logger.display(f"Updating source asset {repr(asset)} with {copy.filepath}/{copy.directory}/{copy.name}")
            if replace_with_asset_dummy(copy, asset, purge=True):
                updated.append((root, copy))
        if updated and self.link_back:
            self._replace_copies_with_links(updated)
            return False  # Already saved
        return bool(updated)

    def _replace_copies_with_links(self, updated):
        remove_backup = get_from_cache(LibraryExportSettings).remove_backup
        save_file(remove_backup=remove_backup)  # The links need the new version on disk
        roots_of_file = defaultdict(dict)
        for root, copy in updated:
            roots_of_file[copy.filepath][identity(copy)] = root
        for filepath, roots in roots_of_file.items():
            bpy.ops.wm.open_mainfile(filepath=filepath)
            linked = False
            for asset in list(get_all_assets_in_file()):
                if root := roots.get(identity_of_data_block(asset)):
                    link_from_asset_dummy(root, asset)
                    linked = True
            if linked:
                save_file(remove_backup=remove_backup)


class ABU_OT_asset_update(Operator, BatchFolderOperator):
    ui_library = LibraryType.UserLibrary.value
    bl_idname = "abu.asset_update"
    bl_label = "Batch Update Assets"
    bl_description = "Batch Update Assets to an asset library"

    operator_settings: PointerProperty(type=AssetUpdateOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True)
