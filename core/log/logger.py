from asset_browser_utilities.core.preferences.tool import get_preferences


class Logger:
    @classmethod
    def display(cls, message):
        if get_preferences().verbose:
            print(message)
