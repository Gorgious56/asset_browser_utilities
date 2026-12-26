from pathlib import Path

import bpy
from bpy.types import Operator, PropertyGroup
from bpy.props import PointerProperty, PointerProperty, BoolProperty, CollectionProperty, StringProperty

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import (
    open_empty_file,
    sanitize_filepath,
    save_file,
    save_file_as,
    save_if_file_exists_and_is_dirty,
)
from asset_browser_utilities.core.file.path import (
    get_folder_from_path,
    open_file_if_different_from_current,
)
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.library.tool import (
    get_directory_name,
    get_blend_data_name_from_directory,
    append_asset,
    NameConflict,
)
from asset_browser_utilities.core.library.prop import LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.tool import BatchFolderOperator, BaseOperatorProps

from asset_browser_utilities.module.library.tool import ensure_asset_uuid
from asset_browser_utilities.module.catalog.tool import CatalogsHelper
from asset_browser_utilities.module.asset.export.tool import get_exported_asset_filepath
from asset_browser_utilities.module.library.link.prop import AssetDummy
from asset_browser_utilities.module.library.link.tool import replace_asset_with_linked_one
from asset_browser_utilities.module.tag.tool import get_uuid_from_tag, has_asset_tag_uuid


class AssetExportPropertyGroup(PropertyGroup):
    filepath: StringProperty()
    assets: CollectionProperty(type=AssetDummy)


class AssetExportOperatorProperties(PropertyGroup, BaseOperatorProps):
    # State of a run, not choices: a batch that is running still reads it
    NOT_COPIED = ("file_exports", "source_filepath", "export_root_folder", "export_filepath")

    individual_files: BoolProperty(
        name="Place Assets in Individual Files",
        description="If this is ON, each asset will be exported to an individual file in the target directory.\
\nEach asset will be placed in a blend file named after itself\
\nBeware of name collisions",
        default=True,
    )
    catalog_folders: BoolProperty(
        name="Add Folders from Catalogs",
        default=True,
    )
    overwrite: BoolProperty(
        name="Overwrite Assets",
        description="Check to overwrite objects if an object with the same name already exists in target file",
        default=True,
    )
    link_back: BoolProperty(
        name="Link Assets Back",
        description="Remove the assets from current file and link back using the exported file as a library",
        default=False,
    )
    file_exports: CollectionProperty(type=AssetExportPropertyGroup)
    source_filepath: StringProperty()
    export_root_folder: StringProperty()
    export_filepath: StringProperty()

    def draw(self, layout, context=None):
        layout.prop(self, "individual_files", icon="NEWFOLDER")
        catalog_folders_row = layout.row()
        catalog_folders_row.prop(self, "catalog_folders", icon="OUTLINER")
        catalog_folders_row.active = self.individual_files
        layout.prop(self, "overwrite", icon="ASSET_MANAGER")
        layout.prop(self, "link_back", icon="LINKED")

    def ensure_asset_uuids_are_unique(self, assets):
        """Checked before any tag is created: a refused export leaves the assets as they were."""
        uuids = [get_uuid_from_tag(tag) for asset in assets if (tag := has_asset_tag_uuid(asset))]
        assert len(uuids) == len(
            set(uuids)
        ), "At least two assets share the same UUID. Please regenerate uuids using Add Smart Tag > UUID."

    def ensure_source_file_has_asset_uuids(self, assets):
        """The uuid is the identity Link and Update rely on, and the processes read it from the file on disk."""
        untagged = [asset for asset in assets if not has_asset_tag_uuid(asset)]
        if not untagged:
            return
        for asset in untagged:
            ensure_asset_uuid(asset)
        try:
            save_file(remove_backup=get_from_cache(LibraryExportSettings).remove_backup)
        except RuntimeError:
            # Or the next export would take these tags for saved ones
            for asset in untagged:
                asset.asset_data.tags.remove(has_asset_tag_uuid(asset))
            raise

    def init_before_exec(self):
        self.source_filepath = bpy.data.filepath
        assets = get_from_cache(AssetFilterSettings).get_objects_that_satisfy_filters()
        self.file_exports.clear()
        catalogs_map = {c[0]: c[1] for c in CatalogsHelper.get_catalogs()}
        self.ensure_asset_uuids_are_unique(assets)
        self.ensure_source_file_has_asset_uuids(assets)
        if self.individual_files:
            file_export_filepaths = {}
            for asset in assets:
                asset_filepath = str(
                    get_exported_asset_filepath(
                        self.export_root_folder,
                        catalogs_map.get(asset.asset_data.catalog_id, ""),
                        asset.name,
                        self.catalog_folders,
                    )
                )
                asset_filepath = sanitize_filepath(asset_filepath)
                if asset_filepath in file_export_filepaths.keys():
                    file_export = file_export_filepaths[asset_filepath]
                else:
                    file_export = self.file_exports.add()
                    file_export.filepath = asset_filepath
                    file_export_filepaths[asset_filepath] = file_export
                new_asset = file_export.assets.add()
                new_asset.name = asset.name
                new_asset.directory = get_directory_name(asset)
        else:
            file_export = self.file_exports.add()
            file_export.filepath = self.export_filepath
            for asset in assets:
                new_asset = file_export.assets.add()
                new_asset.name = asset.name
                new_asset.directory = get_directory_name(asset)
        if not self.overwrite:
            self.discard_assets_already_in_their_target()

    def discard_assets_already_in_their_target(self):
        """Neither export them nor link them back: the local asset would be replaced by the one of the target."""
        for i in range(len(self.file_exports) - 1, -1, -1):
            file_export = self.file_exports[i]
            target = Path(file_export.filepath)
            if not target.exists():
                continue
            names_in_target = self.get_names_in(target)
            for j in range(len(file_export.assets) - 1, -1, -1):
                asset = file_export.assets[j]
                if asset.name in names_in_target[get_blend_data_name_from_directory(asset.directory)]:
                    Logger.display(f"Did not export '{asset.name}', already in '{file_export.filepath}'")
                    file_export.assets.remove(j)
            if not file_export.assets:
                self.file_exports.remove(i)

    def get_names_in(self, target):
        """Names of the data-blocks of a target file, by container."""
        containers = {get_blend_data_name_from_directory(a.directory) for f in self.file_exports for a in f.assets}
        if target == Path(bpy.data.filepath):  # The current file cannot be loaded as a library
            return {name: [b.name for b in getattr(bpy.data, name) if not b.library] for name in containers}
        with bpy.data.libraries.load(str(target)) as (content, _):
            return {name: list(getattr(content, name)) for name in containers}

    def run_in_file(self, attributes=None):
        file_export = self.file_exports[int(attributes["file_index"])]
        target_exists = Path(file_export.filepath).exists()
        if target_exists:
            open_file_if_different_from_current(file_export.filepath)
        else:
            open_empty_file()
        replace = self.overwrite or not target_exists
        for asset_dummy in file_export.assets:
            asset = append_asset(
                self.source_filepath,
                asset_dummy.directory,
                asset_dummy.name,
                on_conflict=NameConflict.REPLACE if replace else NameConflict.KEEP_EXISTING,
            )
            if asset is None:
                Logger.display(f"Did not export '{asset_dummy.name}' to '{file_export.filepath}'")
            else:
                Logger.display(f"Exported Asset '{repr(asset)}' to '{file_export.filepath}'")
        save_file_as(
            filepath=file_export.filepath,
            remove_backup=get_from_cache(LibraryExportSettings).remove_backup,
        )
        return False


class ABU_OT_asset_export(Operator, BatchFolderOperator):
    ui_library = LibraryType.FileCurrent.value
    bl_idname = "abu.asset_export"
    bl_label = "Export Assets"
    bl_description: str = "Export Assets To External File(s)"
    filepath:StringProperty()
    open_files = False  # The files are the targets, which may not exist yet
    no_file_message = "Nothing to export: no asset matches, or they are already in their target files"

    operator_settings: PointerProperty(type=AssetExportOperatorProperties)

    def invoke(self, context, event):
        return self._invoke(context, filter_assets=True, enforce_filebrowser=True)

    def runs_in_current_file(self):
        return False

    def get_refusal(self):
        # The processes read the assets from the file on disk, not from this session
        if not bpy.data.is_saved or bpy.data.is_dirty:
            return "Save the file first: the export reads the assets from the saved file"
        return super().get_refusal()

    def get_files_to_process(self):
        op_props = get_from_cache(AssetExportOperatorProperties)
        op_props.export_filepath = self.filepath
        op_props.export_root_folder = str(get_folder_from_path(self.filepath))
        op_props.init_before_exec()
        self._link_back = op_props.link_back  # Opening the dialog again during the run resets the setting
        return [file_export.filepath for file_export in op_props.file_exports]

    def on_finish(self, succeeded_files):
        if self._link_back:
            for file_export in get_from_cache(AssetExportOperatorProperties).file_exports:
                if file_export.filepath not in succeeded_files:
                    continue  # The local assets are the only ones
                for asset in file_export.assets:
                    blend_data_name = get_blend_data_name_from_directory(asset.directory)
                    replace_asset_with_linked_one(
                        getattr(bpy.data, blend_data_name)[asset.name],
                        file_export.filepath,
                        asset.directory,
                        asset.name,
                        create_liboverrides=False,
                    )
            save_if_file_exists_and_is_dirty()
