import bpy


def build_blender_command(script_filepath, blend_filepath=None, **arguments):
    """Arguments of a background Blender that runs a script, in the form subprocess expects.

    They stay a list: a single string needs quotes, which each system reads in its own way.
    """
    command = [bpy.app.binary_path]
    if blend_filepath is not None:
        command.append(str(blend_filepath))
    # The exit code only applies to the scripts that come after it
    command += ["--background", "--python-exit-code", "1", "--python", str(script_filepath), "--"]
    for name, value in arguments.items():
        command += [f"--{name}", str(value)]
    return command
