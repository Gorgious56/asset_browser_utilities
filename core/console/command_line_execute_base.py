from .parser import ArgumentsParser
import bpy

from ..library.prop import LibraryExportSettings
from ..cache.run_settings import load_run_settings
from ..cache.tool import get_current_operator_properties, get_from_cache
from ..file.save import save_file


class CommandLineExecuteBase:
    file_index: int
    filepath: str
    settings: str

    def __init__(self) -> None:
        parser = ArgumentsParser()
        self.attributes = {
            attr_name: attr_type(parser.get_arg_value(attr_name))
            for attr_name, attr_type in self.__class__.__annotations__.items()
        }

    def run(self):
        load_run_settings(self.attributes["settings"])
        op_props = get_current_operator_properties()
        should_save = op_props.run_in_file(self.attributes)
        if should_save is None or bool(should_save):
            if getattr(op_props, "generate_previews", False):
                while bpy.app.is_job_running("RENDER_PREVIEW"):
                    pass
            save_file(remove_backup=get_from_cache(LibraryExportSettings).remove_backup)
        quit()
