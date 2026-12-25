from pathlib import Path

from asset_browser_utilities.module.catalog.tree import catalog_tree_of


def test_the_catalog_of_a_file_mirrors_its_folders(filepath):
    root = Path("library")
    cases = [
        ("chairs/wood/a.blend", False, "chairs/wood"),
        ("chairs/wood/a.blend", True, "chairs"),
        ("a.blend", False, None),
        ("chair/a.blend", True, None),
    ]

    for file, is_in_own_folder, expected in cases:
        assert catalog_tree_of(root / file, root, is_in_own_folder) == expected, file
