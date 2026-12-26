# Regression guard for: tests stopped before the second Blender, where most of the defects of the audit started
# (#155, 5.3). Each operator is run on two files as its dialog does, through the real command line
from pathlib import Path

import bpy

from asset_browser_utilities.core.cache.tool import get_from_cache
from asset_browser_utilities.core.library.prop import CatalogExportSettings
from asset_browser_utilities.core.operator.tool import BatchFolderOperator
from asset_browser_utilities.core.test.process import can_start_blender, process_two_files
from asset_browser_utilities.module.asset.operator.mark import AssetMarkOperatorProperties
from asset_browser_utilities.module.asset.operator.unmark import AssetUnmarkOperatorProperties
from asset_browser_utilities.module.author.set import AuthorSetOperatorProperties
from asset_browser_utilities.module.catalog.operator.move_from_a_to_b import CatalogMoveFromAToBOperatorProperties
from asset_browser_utilities.module.catalog.operator.move_to import CatalogMoveOperatorProperties
from asset_browser_utilities.module.catalog.operator.remove_from import CatalogRemoveFromOperatorProperties
from asset_browser_utilities.module.catalog.tool import CatalogsHelper
from asset_browser_utilities.module.copyright.set import CopyrightSetOperatorProperties
from asset_browser_utilities.module.custom_operation.operator.operation_custom import OperationCustomOperatorProperties
from asset_browser_utilities.module.description.query import DescriptionQueryFromFileOperatorProperties
from asset_browser_utilities.module.description.set import DescriptionSetOperatorProperties
from asset_browser_utilities.module.license.set import LicenseSetOperatorProperties
from asset_browser_utilities.module.material.operator.merge import MaterialMergeOperatorProperties
from asset_browser_utilities.module.node_tree.operator.merge import NodeTreeMergeOperatorProperties
from asset_browser_utilities.module.node_tree.operator.replace import NodeTreeReplaceOperatorProperties
from asset_browser_utilities.module.preview.operator.extract import PreviewExtractOperatorProperties
from asset_browser_utilities.module.preview.operator.import_ import PreviewImportOperatorProperties
from asset_browser_utilities.module.tag.operator.add_smart import TagAddSmartOperatorProperties
from asset_browser_utilities.module.tag.smart_tag import SmartTag
from asset_browser_utilities.module.tag.tool import TagAddOrRemoveOperatorProperties

# Run through real processes by their own tests, or renaming files without any process
TESTED_ELSEWHERE = {
    "abu.asset_link",
    "abu.asset_link_relocate",
    "abu.asset_update",
    "abu.blend_rename",
    "abu.catalog_remove_empty",
    "abu.catalog_sort_like_folders",
    "abu.model_convert",
}
NOT_ON_EXTERNAL_FILES = {"abu.asset_data_copy", "abu.asset_export", "abu.asset_import"}
# A process without a display cannot render previews
NEEDS_A_DISPLAY = {"abu.preview_generate"}
TESTED_HERE = set()


def _run(operator, op_props_class, make_file, configure=None, **filters):
    """Return the files after the run, or nothing where no Blender can be started."""
    if not can_start_blender():
        return []
    return process_two_files(operator, op_props_class, make_file, configure, **filters)


def _tested(idname):
    TESTED_HERE.add(idname)
    return getattr(bpy.ops.abu, idname.split(".")[1])


def _opened(files):
    for file in files:
        bpy.ops.wm.open_mainfile(filepath=str(file))
        yield file


def _material_asset(name="Wood"):
    material = bpy.data.materials.new(name)
    material.asset_mark()
    return material


def _add_material_asset(file):
    _material_asset()


def _asset_data():
    return bpy.data.materials["Wood"].asset_data


def _set(**values):
    def configure(op_props, folder):
        for name, value in values.items():
            setattr(op_props, name, value)

    return configure


def test_mark(filepath):
    def add_material(file):
        bpy.data.materials.new("Wood").use_fake_user = True

    files = _run(
        _tested("abu.asset_mark"),
        AssetMarkOperatorProperties,
        add_material,
        _set(generate_previews=False),
        filter_types={"materials"},
    )

    for _ in _opened(files):
        assert _asset_data() is not None


def test_unmark(filepath):
    def add_used_material(file):
        mesh = bpy.data.meshes.new("Table")  # Without a user, an unmarked material is not saved
        mesh.materials.append(_material_asset())
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("Table", mesh))

    files = _run(_tested("abu.asset_unmark"), AssetUnmarkOperatorProperties, add_used_material, filter_assets=True)

    for _ in _opened(files):
        assert _asset_data() is None


def test_set_author_copyright_license_and_description(filepath):
    for idname, op_props_class, name in (
        ("abu.author_set", AuthorSetOperatorProperties, "author"),
        ("abu.copyright_set", CopyrightSetOperatorProperties, "copyright"),
        ("abu.license_set", LicenseSetOperatorProperties, "license"),
        ("abu.description_set", DescriptionSetOperatorProperties, "description"),
    ):
        files = _run(
            _tested(idname), op_props_class, _add_material_asset, _set(**{name: "Zoé"}), filter_assets=True
        )

        for _ in _opened(files):
            assert getattr(_asset_data(), name) == "Zoé", idname


def test_query_description_from_file(filepath):
    def write_license(op_props, folder):
        (folder / "license.txt").write_text("author:Zoé", encoding="utf-8")
        op_props.detect_author = True

    files = _run(
        _tested("abu.description_query_from_file"),
        DescriptionQueryFromFileOperatorProperties,
        _add_material_asset,
        write_license,
        filter_assets=True,
    )

    for _ in _opened(files):
        assert (_asset_data().description, _asset_data().author) == ("author:Zoé", "Zoé")


def _tag(name, add):
    def configure(op_props, folder):
        op_props.init(add=add)
        op_props.tag_collection.items[0].name = name

    return configure


def test_add_tags(filepath):
    files = _run(
        _tested("abu.tag_add"),
        TagAddOrRemoveOperatorProperties,
        _add_material_asset,
        _tag("chair", add=True),
        filter_assets=True,
    )

    for _ in _opened(files):
        assert [tag.name for tag in _asset_data().tags] == ["chair"]


def test_remove_tags(filepath):
    def add_tagged_material(file):
        tags = _material_asset().asset_data.tags
        tags.new("old")
        tags.new("kept")

    files = _run(
        _tested("abu.tag_remove"),
        TagAddOrRemoveOperatorProperties,
        add_tagged_material,
        _tag("old", add=False),
        filter_assets=True,
    )

    for _ in _opened(files):
        assert [tag.name for tag in _asset_data().tags] == ["kept"]


def test_add_smart_tags(filepath):
    def add_mesh_asset(file):
        bpy.ops.mesh.primitive_plane_add()
        bpy.context.object.asset_mark()

    files = _run(
        _tested("abu.tag_add_smart"),
        TagAddSmartOperatorProperties,
        add_mesh_asset,
        _set(operation=SmartTag.VertexCount.value, increment=1),
        filter_assets=True,
    )

    for _ in _opened(files):
        tags = [tag.name for tag in bpy.data.objects["Plane"].asset_data.tags]
        assert [tag for tag in tags if "Vertices" in tag] == ["< 4 Vertices"], tags


def _catalogs(folder, *trees):
    """Create the definitions in the folder of the files, and point the lists of catalogs to it."""
    get_from_cache(CatalogExportSettings).path = str(folder)
    helper = CatalogsHelper(folder / CatalogsHelper.CATALOGS_FILENAME)
    return [helper.ensure_or_create_catalog_definition(tree) for tree in trees]


def _catalog_id_by_file(files):
    return [_asset_data().catalog_id for _ in _opened(files)]


def test_move_to_catalog(filepath):
    chosen = []

    def choose(op_props, folder):
        chosen.extend(_catalogs(folder, "chairs"))
        op_props.init()
        op_props.catalog.catalog = chosen[0]

    files = _run(
        _tested("abu.catalog_move"), CatalogMoveOperatorProperties, _add_material_asset, choose, filter_assets=True
    )

    assert _catalog_id_by_file(files) == chosen * len(files)


def _add_material_in_first_catalog(file):
    _material_asset().asset_data.catalog_id = "11111111-1111-1111-1111-111111111111"


def _write_two_catalogs(folder):
    get_from_cache(CatalogExportSettings).path = str(folder)
    (folder / CatalogsHelper.CATALOGS_FILENAME).write_text(
        "VERSION 1\n\n11111111-1111-1111-1111-111111111111:chairs:chairs\n"
        "22222222-2222-2222-2222-222222222222:tables:tables\n",
        encoding="utf-8",
    )


def test_move_from_a_catalog_to_another(filepath):
    def choose(op_props, folder):
        _write_two_catalogs(folder)
        op_props.init()
        op_props.catalog_from.catalog = "11111111-1111-1111-1111-111111111111"
        op_props.catalog_to.catalog = "22222222-2222-2222-2222-222222222222"

    files = _run(
        _tested("abu.catalog_move_from_a_to_b"),
        CatalogMoveFromAToBOperatorProperties,
        _add_material_in_first_catalog,
        choose,
        filter_assets=True,
    )

    assert _catalog_id_by_file(files) == ["22222222-2222-2222-2222-222222222222"] * len(files)


def test_remove_from_a_catalog(filepath):
    def choose(op_props, folder):
        _write_two_catalogs(folder)
        op_props.init()
        op_props.catalog.catalog = "11111111-1111-1111-1111-111111111111"

    files = _run(
        _tested("abu.catalog_remove_from"),
        CatalogRemoveFromOperatorProperties,
        _add_material_in_first_catalog,
        choose,
        filter_assets=True,
    )

    # Blender writes an asset without a catalog with a null id
    assert set(_catalog_id_by_file(files)) <= {"00000000-0000-0000-0000-000000000000"}


def test_merge_materials(filepath):
    def add_duplicate(file):
        duplicate = _material_asset().copy()
        mesh = bpy.data.meshes.new("Table")
        mesh.materials.append(duplicate)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("Table", mesh))

    files = _run(
        _tested("abu.material_merge"), MaterialMergeOperatorProperties, add_duplicate, _set(execute_all=True)
    )

    for _ in _opened(files):
        assert bpy.data.objects["Table"].data.materials[0].name == "Wood"


def _add_node_groups(*names):
    """Give each group a user: an object whose modifier runs it."""
    for name in names:
        group = bpy.data.node_groups.new(name, "GeometryNodeTree")
        group.use_fake_user = True
        user = bpy.data.objects.new(f"user of {name}", bpy.data.meshes.new(name))
        user.modifiers.new("nodes", "NODES").node_group = group
        bpy.context.scene.collection.objects.link(user)


def _group_of(object_name):
    return bpy.data.objects[object_name].modifiers[0].node_group.name


def test_merge_node_trees(filepath):
    files = _run(
        _tested("abu.node_tree_merge"),
        NodeTreeMergeOperatorProperties,
        lambda file: _add_node_groups("Wood", "Wood.001"),
        _set(tree_type="GEOMETRY", execute_all=True),
    )

    for _ in _opened(files):
        assert _group_of("user of Wood.001") == "Wood"


def test_replace_node_trees(filepath):
    files = _run(
        _tested("abu.node_tree_replace"),
        NodeTreeReplaceOperatorProperties,
        lambda file: _add_node_groups("Old", "New"),
        _set(tree_type="GEOMETRY", node_tree_old="Old", node_tree_new="New"),
    )

    for _ in _opened(files):
        assert _group_of("user of Old") == "New"


def _add_material_with_preview(file):
    preview = _material_asset(file.stem).preview_ensure()
    preview.image_size = (2, 2)
    preview.image_pixels_float = [1.0, 0.0, 0.0, 1.0] * 4


def test_extract_previews(filepath):
    files = _run(
        _tested("abu.preview_extract"), PreviewExtractOperatorProperties, _add_material_with_preview, filter_assets=True
    )

    assert all(Path(file).with_suffix(".png").exists() for file in files)


def test_import_previews(filepath):
    def write_image(op_props, folder):
        image = bpy.data.images.new("Wood", 4, 4)
        image.pixels = [0.0, 1.0, 0.0, 1.0] * 16
        image.filepath_raw, image.file_format = str(folder / "Wood.png"), "PNG"
        image.save()

    files = _run(
        _tested("abu.preview_import"), PreviewImportOperatorProperties, _add_material_asset, write_image, filter_assets=True
    )

    for _ in _opened(files):
        assert any(bpy.data.materials["Wood"].preview.image_pixels_float)


def test_custom_operations(filepath):
    def add_prefix(op_props, folder):
        op_props.ensure_operations_amount()
        setting = op_props.operations[0]
        setting.type, setting.enum_value, setting.string_value = "RENAME_ASSET", "Prefix", "new_"

    files = _run(
        _tested("abu.operation_custom"), OperationCustomOperatorProperties, _add_material_asset, add_prefix, filter_assets=True
    )

    for _ in _opened(files):
        assert [material.name for material in bpy.data.materials] == ["new_Wood"]


def test_zz_every_operator_on_files_has_a_run_on_external_files(filepath):
    """Named to come after the others, which record what they run."""
    if not can_start_blender():
        return
    registered = {
        cls.bl_idname for cls in bpy.types.Operator.__subclasses__() if issubclass(cls, BatchFolderOperator)
    }

    assert registered == TESTED_HERE | TESTED_ELSEWHERE | NOT_ON_EXTERNAL_FILES | NEEDS_A_DISPLAY
