from pathlib import Path


def catalog_tree_of(filepath, root_folder, is_file_in_own_folder=False):
    """Catalog path that mirrors the folders between the root and a file, or None for a file that has none.

    "is_file_in_own_folder" leaves out the folder that only holds this file.
    """
    folder = Path(filepath).relative_to(root_folder).parent
    if is_file_in_own_folder:
        folder = folder.parent
    return folder.as_posix() if folder.parts else None
