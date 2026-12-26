import json
import sys


class ArgumentsParser:
    def __init__(self):
        argv = sys.argv
        argv = argv[argv.index("--") + 1 :]  # get all args after "--"
        self.argv = argv

    def get_arg_index(self, arg_name):
        return self.argv.index("--" + arg_name) + 1

    def get_arg_value(self, arg_name, cast=None):
        index = self.get_arg_index(arg_name)
        try:
            if cast is None:
                return self.argv[index]
            else:
                return cast(json.loads(self.argv[index]))
        except IndexError:
            return None
