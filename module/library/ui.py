import bpy


def draw(self, context):
    self.layout.operator("abu.asset_libraries_sort")


def register():
    bpy.types.USERPREF_PT_assets.prepend(draw)


def unregister():
    bpy.types.USERPREF_PT_assets.remove(draw)
