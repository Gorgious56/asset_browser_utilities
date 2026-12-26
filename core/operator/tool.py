import webbrowser
from pathlib import Path

import bpy
import bpy.app.timers
from bpy.types import OperatorFileListElement
from bpy.props import StringProperty, CollectionProperty, EnumProperty, BoolProperty
from bpy_extras.io_utils import ImportHelper

from asset_browser_utilities.core.preferences.tool import get_preferences
from asset_browser_utilities.core.tool import copy_property_group, keep_strings
from asset_browser_utilities.core.cache.tool import get_current_operator_properties, get_presets, get_from_cache
from asset_browser_utilities.core.filter.main import AssetFilterSettings
from asset_browser_utilities.core.library.prop import CatalogExportSettings, LibraryExportSettings, LibraryType
from asset_browser_utilities.core.operator.prop import CurrentOperatorProperty
from asset_browser_utilities.core.process.batch import get_running_batch, start_batch

from asset_browser_utilities.module.asset.prop import SelectedAssetRepresentations


class ABU_OT_open_url(bpy.types.Operator):
    bl_idname = "abu.open_url"
    bl_label = "Open URL"
    bl_options = {"UNDO", "REGISTER"}
    url: bpy.props.StringProperty()  # type: ignore

    def execute(self, context):
        if self.url:
            webbrowser.open(str(self.url))
        return {"FINISHED"}


class BaseOperatorProps:
    max_processes = None  # Files handled at the same time. None: as many as the preferences allow

    def get_assets(self):
        return get_from_cache(AssetFilterSettings).get_objects_that_satisfy_filters()

    def filter_files(self, files):
        """The files this operation has something to do in, among those the user chose."""
        return files

    def prepare(self, files):
        """Called once, before the processes start: for what they would otherwise write concurrently."""

    def run_in_file(self, attributes=None):
        assets = self.get_assets()
        should_save = False
        for asset in assets:
            result = self.run_on_asset(asset)
            if result is None or bool(result):
                should_save = True
        return should_save  # False when nothing matches: None would mean "save"


def update_preset(self, context):
    preset_name = self.preset
    if preset_name == "ABU_DEFAULT":
        preset = get_preferences().defaults
    else:
        preset = next(p for p in get_preferences().presets if p.name == preset_name)
    # A preset is made of the filters and of the settings of one operator. The rest of the cache is the state of the
    # session: selected assets, folder of the catalogs, operator that is open
    copy_property_group(preset.asset_filter_settings, get_from_cache(AssetFilterSettings))
    current_op_properties = get_current_operator_properties()
    if current_op_properties is not None:
        # What was typed in the dialog the last time stays, unless the preset has something to put there
        source = preset.get(type(current_op_properties))
        copy_property_group(source, current_op_properties, keep_untouched_groups=True)


class BatchFolderOperator(ImportHelper):
    bl_options: set[str] = {"UNDO"}
    ui_library = LibraryType.All
    file_extensions = ("blend",)
    filter_glob: StringProperty(
        default="",
        options={"HIDDEN"},
        maxlen=255,  # Max internal buffer length, longer would be clamped.
    )
    filter_assets: BoolProperty()
    preset: EnumProperty(name="Preset", items=keep_strings(get_presets), update=update_preset)
    source: StringProperty()
    # https://docs.blender.org/api/current/bpy.types.OperatorFileListElement.html
    files: CollectionProperty(type=OperatorFileListElement, options={"HIDDEN", "SKIP_SAVE"})
    directory: StringProperty()
    open_files = True  # Each process starts on its file. Otherwise, on the startup file
    _timer = None  # Only while a batch runs
    no_file_message = "No file to process: check the folder and the filters"

    def _invoke(
        self,
        context,
        allow_remove_backup=True,
        filter_assets=False,
        filter_type=True,
        filter_selection=True,
        filter_name=True,
        enforce_filebrowser=False,
        init_operator_settings_arguments: dict = None,
    ):
        self.filter_assets = filter_assets
        self.filter_types = filter_type
        self.filter_selection = filter_selection
        self.filter_name = filter_name

        library_settings = self.init_library_settings(allow_remove_backup)
        self.set_current_operator()  # Before the preset, which goes to the current operator
        update_preset(self, context)
        self.update_asset_filter_allow()
        self.init_operator_settings(init_operator_settings_arguments)
        self.init_selected_assets(context)

        if library_settings.source in (LibraryType.FolderExternal.value, LibraryType.FileExternal.value):
            self.filter_glob = (
                ";".join(f"*.{extension}" for extension in self.file_extensions)
                if library_settings.source == LibraryType.FileExternal.value
                else ""
            )
            context.window_manager.fileselect_add(self)
            return {"RUNNING_MODAL"}
        else:
            if enforce_filebrowser:
                context.window_manager.fileselect_add(self)
                return {"RUNNING_MODAL"}
            else:
                return context.window_manager.invoke_props_dialog(self)

    def _invoke_without_asset_filters(self, context):
        """For the operations that do not read the assets: a filter would be offered and do nothing."""
        # The selection of the Asset Browser still chooses which external files are processed
        is_current_file = self._requested_source() == LibraryType.FileCurrent.value
        return self._invoke(context, filter_type=False, filter_name=False, filter_selection=not is_current_file)

    def set_current_operator(self):
        if hasattr(self, "operator_settings"):
            get_from_cache(CurrentOperatorProperty).class_name = str(self.operator_settings.__class__)

    def init_operator_settings(self, init_args):
        current_operator_settings = get_current_operator_properties()
        if hasattr(current_operator_settings, "init"):
            if init_args is not None:
                current_operator_settings.init(**init_args)
            else:
                current_operator_settings.init()

    def _requested_source(self):
        """The source the menu asked for. Without one, that of the operation before."""
        return self.source or get_from_cache(LibraryExportSettings).source

    def init_library_settings(self, allow_remove_backup):
        library_settings = get_from_cache(LibraryExportSettings)
        library_settings.init(remove_backup_allow=allow_remove_backup)
        library_settings.source = self._requested_source()
        library_settings.filepath_start = bpy.data.filepath
        return library_settings

    def init_selected_assets(self, context):
        selected_assets_prop = get_from_cache(SelectedAssetRepresentations)
        selected_assets_prop.init()
        selected_assets_prop.add_assets(context.selected_assets)
        selected_assets_prop.set_active(context.asset)

    def execute(self, context):
        self.write_filepath_to_cache()
        get_from_cache(AssetFilterSettings).filter_catalog.keep_choice()
        refusal = self.get_refusal()
        if refusal:
            self.report({"ERROR"}, refusal)
            return {"CANCELLED"}
        if self.runs_in_current_file():
            get_current_operator_properties().run_in_file()
            return {"FINISHED"}
        return self.process_files(context)

    def runs_in_current_file(self):
        return get_from_cache(LibraryExportSettings).source == LibraryType.FileCurrent.value

    def get_refusal(self):
        """Why the operation cannot run, as a message for the user, or None.

        A choice left blank has to be refused here: a list would become its first item in the batch.
        """
        # The menus only offer these for a user library, the operator search does not know that
        is_user_library_only = self.ui_library == LibraryType.UserLibrary.value
        if is_user_library_only and get_from_cache(LibraryExportSettings).source != self.ui_library:
            return "Choose Batch Operations > User Library first"
        return None

    def process_files(self, context):
        if get_running_batch():
            self.report({"ERROR"}, "Wait for the end of the batch that is running")
            return {"CANCELLED"}
        files = self.get_files_to_process()
        if not files:
            self.report({"WARNING"}, self.no_file_message)
            return {"CANCELLED"}
        return self.process_selected_files(context, files)

    def process_selected_files(self, context, files):
        op_props = get_current_operator_properties()
        op_props.prepare(files)
        name = op_props.__class__.__name__.replace("OperatorProperties", "")
        self._batch = start_batch(name, files, open_files=self.open_files, max_running=op_props.max_processes)
        # The batch goes on by itself: the timer only wakes up this operator, which reports the result
        self._timer = context.window_manager.event_timer_add(time_step=0.1, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        queue = self._batch.queue
        if not queue.is_finished:
            return {"PASS_THROUGH"}
        self.cancel(context)
        self.report({"ERROR"} if queue.failed else {"INFO"}, self._batch.summary)
        self.on_finish(queue.succeeded)
        return {"FINISHED"}

    def cancel(self, context):
        """Called by Blender when the dialog is closed, or when another file is opened during a batch."""
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None

    def on_finish(self, succeeded_files):
        return

    def write_filepath_to_cache(self):
        library_settings = get_from_cache(LibraryExportSettings)
        library_settings.folder = self.directory
        library_settings.files = [self.directory + f.name for f in self.files]
        if self.directory:
            get_from_cache(CatalogExportSettings).path = self.directory

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "preset")

        get_from_cache(LibraryExportSettings).draw(layout, context)
        if hasattr(self, "operator_settings") and self.operator_settings and hasattr(self.operator_settings, "draw"):
            get_from_cache(self.operator_settings.__class__).draw(layout)
        get_from_cache(AssetFilterSettings).draw(layout, context)

    def update_asset_filter_allow(self):
        get_from_cache(AssetFilterSettings).init_asset_filter_settings(
            filter_selection=self.filter_selection,
            filter_assets=self.filter_assets,
            filter_types=self.filter_types,
            filter_name=self.filter_name,
        )

    def filter_files(self, files):
        filter_selection = get_from_cache(AssetFilterSettings).filter_selection
        if filter_selection.is_applied and filter_selection.selection_type == "Asset Browser":
            files_filter = set()
            for asset_representation in get_from_cache(SelectedAssetRepresentations).assets:
                files_filter.add(Path(asset_representation.full_library_path))
            for file in reversed(files):
                if Path(file) not in files_filter:
                    files.remove(file)
        return get_current_operator_properties().filter_files(files)

    def get_files_to_process(self):
        return self.filter_files(get_from_cache(LibraryExportSettings).get_files(self.file_extensions))
