# This whole addon is released under CC0 licence. Do with it what you wish.
# Backup your files. No result guaranteed whatsoever.


from . import auto_load
from .core.cache.prop import Cache


def register():
    auto_load.init()
    Cache.init(auto_load.modules)
    auto_load.register()


def unregister():
    auto_load.unregister()


if __name__ == "__main__":
    register()
