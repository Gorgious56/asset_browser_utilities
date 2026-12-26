from pathlib import Path
from collections import defaultdict

import bpy
from bpy.types import PropertyGroup
from bpy.props import BoolProperty, StringProperty, CollectionProperty, PointerProperty

from asset_browser_utilities.core.prop import AnyID
from asset_browser_utilities.core.log.logger import Logger
from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.file.save import sanitize_stem
from asset_browser_utilities.core.library.prop import LibraryExportSettings
from asset_browser_utilities.core.library.tool import (
    get_directory_name,
    get_blend_data_name,
    get_files_in_folder,
)
from asset_browser_utilities.core.filter.type import get_types
from asset_browser_utilities.core.library.reader import assets_and_users_of_blend_file, is_used_by

from asset_browser_utilities.module.library.tool import ensure_asset_uuid


def identity(asset):
    """What makes two dummies stand for the same asset.

    The uuid alone does not: duplicating an asset in Blender copies it to the variant, which only differs by its name.
    """
    return asset.uuid, asset.directory, asset.name


def identity_of_data_block(data_block):
    """None for linked data: a file only holds a copy of an asset when the data is its own."""
    if data_block.library is not None:
        return None
    return ensure_asset_uuid(data_block), get_directory_name(data_block), data_block.name


def _main_assets(filepath, assets, users):
    """The assets a file is named after, leaving out those another one of them depends on."""
    named = [asset for asset in assets if is_named_after(filepath, asset.name)]
    return [asset for asset in named if not any(is_used_by(asset, other, users) for other in named if other != asset)]


def is_named_after(filepath, asset_name):
    """Export replaces what a file name cannot hold. The case is ignored, as some file systems do."""
    names = (asset_name, sanitize_stem(asset_name))
    return Path(filepath).stem.casefold() in (name.casefold() for name in names)


class AssetDummyWithPointer(PropertyGroup):
    asset: PointerProperty(type=AnyID)
    name: StringProperty()
    directory: StringProperty()
    filepath: StringProperty()
    blenddata_name: StringProperty()
    uuid: StringProperty()


class AssetLibraryDummyWithPointer(PropertyGroup):
    assets: CollectionProperty(type=AssetDummyWithPointer)


class AssetDummy(PropertyGroup):
    name: StringProperty()
    directory: StringProperty()
    filepath: StringProperty()
    blenddata_name: StringProperty()
    uuid: StringProperty()
    is_source: BoolProperty()
    is_dependency: BoolProperty()  # Of the asset its file is named after

    def init(self, blend_filepath, directory, name, blenddata_name, uuid) -> None:
        self.name = name
        self.directory = directory
        self.filepath = str(blend_filepath)
        self.blenddata_name = blenddata_name
        self.uuid = uuid

    def __str__(self):
        return f"{self.filepath}, {self.name}, {self.uuid}"


class AssetLibraryDummy(PropertyGroup):
    NOT_COPIED = ("assets", "unique_assets_indices")  # Read from the library, not chosen

    assets: CollectionProperty(type=AssetDummy)

    def init_assets(self):
        library_settings = get_from_cache(LibraryExportSettings)
        library_path = Path(library_settings.library_user_path)
        blend_files = get_files_in_folder(library_path, recursive=True)
        Logger.display(f"Checking the content of library '{library_path}' :")          
        asset_types = {asset_type[0] for asset_type in get_types()}
        for i, blend_file in enumerate(blend_files):
            Logger.display(f"Fetching data... {len(blend_files) - i} files left")
            # Not opened: that would discard the unsaved work of the current file
            with assets_and_users_of_blend_file(blend_file) as (assets, users):
                assets = [asset for container_name, asset in assets if container_name in asset_types]
                main_assets = _main_assets(blend_file, assets, users)
                for asset in assets:
                    new_asset_dummy = self.assets.add()
                    new_asset_dummy.init(
                        blend_file,
                        get_directory_name(asset),
                        asset.name,
                        get_blend_data_name(asset),
                        ensure_asset_uuid(asset),
                    )
                    new_asset_dummy.is_dependency = any(main != asset and is_used_by(asset, main, users) for main in main_assets)

    def populate(self):
        self.assets.clear()
        self.init_assets()
        self.mark_sources()

    def mark_sources(self):
        """A source is held by its own file: it is named after it, as Export creates them.

        Besides it, the file only holds assets it depends on, which Export brings along, each held by its own file too.
        """
        assets_of_file = defaultdict(list)
        for asset in self.assets:
            assets_of_file[asset.filepath].append(asset)
        candidates = []
        for filepath, assets in assets_of_file.items():
            mains = [a for a in assets if not a.is_dependency and is_named_after(filepath, a.name)]
            if len(mains) == 1 and all(a == mains[0] or a.is_dependency for a in assets):
                candidates.append(mains[0])
        with_own_file = {identity(asset) for asset in candidates}
        for asset in candidates:
            others = (a for a in assets_of_file[asset.filepath] if a != asset)
            asset.is_source = all(identity(other) in with_own_file for other in others)

    def source_of(self, asset):
        """The asset the other copies of this one refer to, or None when there is none or several."""
        sources = [a for a in self.copies_of(asset) if a.is_source]
        return sources[0] if len(sources) == 1 else None

    def assets_to_link(self, filepath):
        """(copy, source asset) pairs: the copies held by a file that a link to their source can replace."""
        return [
            (copy, source)
            for copy in self.by_filepath(filepath)
            if (source := self.source_of(copy)) and source.filepath != filepath
        ]

    def assets_to_update(self, filepath):
        """(source asset, copy) pairs: the sources held by a file that have exactly one copy elsewhere.

        Blender does not date assets: with several copies, nothing tells which one is the new version.
        What an export brought along is not a new version, and an export holding such dependencies is not updated:
        appending the new version would leave two of each in it.
        """
        pairs = []
        for asset in self.by_filepath(filepath):
            if self.source_of(asset) != asset:
                continue
            copies = [a for a in self.copies_of(asset) if a.filepath != filepath and not a.is_dependency]
            if copies and self.how_many_assets_in_filepath(filepath) > 1:
                Logger.display(f"Not updated, '{asset.name}' was exported with its dependencies: export it again")
            elif len(copies) == 1:
                pairs.append((asset, copies[0]))
            elif copies:
                files = ", ".join(copy.filepath for copy in copies)
                Logger.display(f"Not updated, '{asset.name}' has several copies: {files}")
        return pairs

    def copies_of(self, asset):
        return (a for a in self.by_uuid(asset.uuid) if identity(a) == identity(asset))

    def location_of(self, asset):
        """Where to link an asset from: its source, or its only copy. None, and logged, when several files could be."""
        copies = list(self.copies_of(asset))
        candidates = [a for a in copies if a.is_source] or copies
        if len(candidates) > 1:
            files = ", ".join(candidate.filepath for candidate in candidates)
            Logger.display(f"Not relocated, '{asset.name}' could come from several files: {files}")
        return candidates[0] if len(candidates) == 1 else None

    def by_attribute(self, attr, value):
        for asset in self.assets:
            if getattr(asset, attr) == value:
                yield asset

    def by_uuid(self, uuid):
        if not uuid:
            return None
        yield from self.by_attribute("uuid", uuid)

    def by_directory(self, directory: str):
        yield from self.by_attribute("directory", directory.lower())

    def by_name(self, name):
        yield from self.by_attribute("name", name)

    def by_directory_and_name(self, directory, name):
        assets = set(self.by_name(name))
        assets.intersection_update(self.by_directory(directory))
        yield from assets

    def intersect(self, **args):
        assets = set(self.assets[:])
        for attr_name, attr_value in args.items():
            assets.intersection_update(self.by_attribute(attr_name, attr_value))
        yield from assets

    def by_blend_data_name_and_name(self, blenddata_name, name):
        assets = set(self.by_name(name))
        assets.intersection_update(self.by_attribute("blenddata_name", blenddata_name))
        yield from assets

    def by_filepath(self, filepath=None):
        yield from self.by_attribute("filepath", filepath)

    def how_many_assets_in_filepath(self, filepath):
        return len(list(self.by_filepath(filepath)))


def register():
    bpy.types.Library.abu_asset_library_dummy = PointerProperty(type=AssetLibraryDummyWithPointer)
