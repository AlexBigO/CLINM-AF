"""
file: clinmaf_fstream_utils.py
brief: Utils to handle file input/output
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from os.path import expanduser, expandvars
from pathlib import Path


def read_path(path: str) -> str:
    """
    Helper function to read file path if shell variable is in it

    Args:
        path (str): Path to a file

    Returns:
        str: Absolute path to the file
    """
    if "$" in path:  # only run if a shell variable is in the name
        expanded_str = expandvars(expanduser(path))
        abs_path = Path(expanded_str).resolve()
        return str(abs_path)
    return path
