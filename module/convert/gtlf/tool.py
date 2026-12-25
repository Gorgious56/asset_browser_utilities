from collections import Counter

# File type chosen by the user -> extensions of the files to look for
MODEL_EXTENSIONS = {
    "gltf": ("gltf", "glb"),
    "fbx": ("fbx",),
    "stl": ("stl",),
    "obj": ("obj",),
}


def models_of_folder(model, extensions):
    return [file for extension in extensions for file in model.parent.glob(f"*.{extension}")]


def blend_path_for_model(model, extensions):
    """Where to save the converted model: named after its folder, unless the folder holds several models."""
    siblings = models_of_folder(model, extensions)
    if len(siblings) <= 1:
        name = model.parent.parent.name if model.parent.name == "source" else model.parent.name
    elif Counter(file.stem for file in siblings)[model.stem] > 1:
        name = f"{model.stem}_{model.suffix[1:]}"
    else:
        name = model.stem
    return model.parent / f"{name}.blend"
