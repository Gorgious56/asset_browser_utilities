import bpy

from ..package import ADDON_PACKAGE

def get_preferences():
    return bpy.context.preferences.addons[ADDON_PACKAGE].preferences
