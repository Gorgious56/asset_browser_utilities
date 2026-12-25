from collections import Counter


def _is_taken(target, source):
    if not target.exists() and not target.is_symlink():
        return False
    # On a file system that ignores the case, a change of case finds the source itself. A link to the source does not
    # count: renaming over its target would leave a link to itself and no data
    is_change_of_case = target.name.lower() == source.name.lower() and not source.is_symlink()
    return not (is_change_of_case and target.exists() and target.samefile(source))


def plan_renames_to_folder_name(files, locked_files=()):
    """Return the (source, target) renames that give each file the name of its folder, and the files left alone.

    A file is left alone when renaming it could destroy another one, or when it is locked.
    """
    sources = [file for file in files if file.stem != file.parent.name]
    targets = [file.with_stem(file.parent.name) for file in sources]
    claims = Counter(targets)
    renames, skipped = [], []
    for source, target in zip(sources, targets):
        if claims[target] > 1 or _is_taken(target, source) or source in locked_files:
            skipped.append(source)
        else:
            renames.append((source, target))
    return renames, skipped
