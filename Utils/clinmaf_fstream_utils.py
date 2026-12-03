"""
file: clinmaf_fstream_utils.py
brief: Utils to handle file input/output
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from os.path import expanduser, expandvars
from pathlib import Path
from logger import Logger as LOG


def read_path(path: str | list[str]) -> str | list[str]:
    """
    Helper function to read file path if shell variable is in it

    Args:
        path (str): Path to a file

    Returns:
        str: Absolute path to the file
    """
    if isinstance(path, list):
        paths = []
        for p in path:
            if "$" in p:  # only run if a shell variable is in the name
                expanded_str = expandvars(expanduser(p))
                abs_path = Path(expanded_str).resolve()
                paths.append(str(abs_path))
        return paths
    # safety
    if not isinstance(path, str):
        LOG(f"{path} must be a string or a list of strings!", "FATAL")
    if "$" in path:  # only run if a shell variable is in the name
        expanded_str = expandvars(expanduser(path))
        abs_path = Path(expanded_str).resolve()
        return str(abs_path)
    return path


def mkdir(name_dir: str, parents=True, force=True) -> None:
    """
    Helper method to create a directory

    Args:
        name_dir (str): Path of the directory
        parents (bool, optional): Equivalent of -p option of mkdir. Defaults to True.
        force (bool, optional): Ignores FileExistsError. Defaults to True.
    """
    Path(name_dir).mkdir(parents=parents, exist_ok=force)
