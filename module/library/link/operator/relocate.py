import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty

from asset_browser_utilities.core.file.path import is_this_current_file
from asset_browser_utilities.core.library.prop import LibraryType
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.operator.tool import (
    BatchFolderOperator,
    BaseOperatorProps,
)

from asset_browser_utilities.module.library.link.prop import AssetLibraryDummy
from asset_browser_utilities.module.library.link.tool import link_from_asset_dummy


class AssetLinkRelocateOperatorProperties(PropertyGroup, BaseOperatorProps):
    library: PointerProperty(type=AssetLibraryDummy)

    def draw(self, layout, context=None):
        return

    def filter_files(self, files):
        self.library.populate()  # Here: the library may have been chosen in the dialog
        return files

    def run_in_file(self, attributes=None):
        overridden = {i.override_library.reference for i in bpy.data.user_map() if i.override_library}
        should_save = self._relocate_overridden_libraries(overridden)
        for blend_data_library in bpy.data.libraries:
            if blend_data_library.is_missing:
                for asset_dummy in blend_data_library.abu_asset_library_dummy.assets:
                    corresponding_asset_dummy = self.library.location_of(asset_dummy)
                    if corresponding_asset_dummy and asset_dummy.asset.get() not in overridden:
                        should_save = True
                        link_from_asset_dummy(
                            corresponding_asset_dummy,
                            asset_dummy.asset.get(),
                            purge=True,
                        )
            for linked_asset in blend_data_library.users_id:
                if linked_asset.is_missing and linked_asset not in overridden:
                    for linked_asset_dummy in blend_data_library.abu_asset_library_dummy.assets:
                        if linked_asset_dummy.asset.get() == linked_asset:
                            corresponding_asset_dummy = self.library.location_of(linked_asset_dummy)
                            if corresponding_asset_dummy:
                                should_save = True
                                link_from_asset_dummy(corresponding_asset_dummy, linked_asset, purge=True)
                                break
        return should_save

    def _relocate_overridden_libraries(self, overridden):
        """Blender keeps the library overrides, and what was changed in them, when the whole library is relocated.

        Replacing the linked data, as for the other assets, would leave its override on the missing file. When its
        assets are now in several files, or in the current one, the library cannot be relocated: it is left as it is.
        """
        relocations = []
        for library in bpy.data.libraries:
            dummies = library.abu_asset_library_dummy.assets
            if not library.is_missing or not any(dummy.asset.get() in overridden for dummy in dummies):
                continue
            locations = {getattr(self.library.location_of(dummy), "filepath", None) for dummy in dummies}
            filepath = next(iter(locations))
            if len(locations) == 1 and filepath and not is_this_current_file(filepath):
                relocations.append((library, filepath))
            else:
                Logger.display(f"Not relocated, overridden assets of '{library.filepath}' have no single new file")
        for library, filepath in relocations:  # Not while iterating: reloading changes the libraries
            library.filepath = filepath
            library.reload()
        return bool(relocations)


class ABU_OT_asset_link_relocate(Operator, BatchFolderOperator):
    ui_library = LibraryType.UserLibrary.value
    bl_idname = "abu.asset_link_relocate"
    bl_label = "Batch Relocate Links"
    bl_description = "Batch relocate linked assets from an asset library"

    operator_settings: PointerProperty(type=AssetLinkRelocateOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True)
