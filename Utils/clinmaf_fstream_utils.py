"""
file: clinmaf_fstream_utils.py
brief: Utils to handle file input/output
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from os import environ
from os.path import expanduser, expandvars
import re
from pathlib import Path
from logger import Logger as LOG

# Matches ${NAME} or $NAME; \w+ is greedy, so $CLINMAF is read as CLINMAF, not CLINM
_VAR_RE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")


def read_path(path: str, strict: bool = True) -> str:
    def repl(m):
        name = m.group(1) or m.group(2)
        if name in environ:
            return environ[name]
        if strict:
            raise KeyError(f"Environment variable '{name}' is not set (in path: {path})")
        return m.group(0)  # leave it untouched

    if isinstance(path, list):
        return [read_path(p) for p in path]

    return expanduser(_VAR_RE.sub(repl, path))


# def read_path(path: str | list[str]) -> str | list[str]:
#     """
#     Helper function to expand shell variables and user home (~) in file paths.
#     """
#     if isinstance(path, list):
#         return [read_path(p) for p in path]

#     if not isinstance(path, str):
#         LOG(f"{path} must be a string or a list of strings!", "FATAL")
#         raise TypeError(f"{path} must be a string or a list of strings!")

#     expanded_str = expandvars(expanduser(path))
#     return str(Path(expanded_str).resolve())


def mkdir(name_dir: str, parents=True, force=True) -> None:
    """
    Helper method to create a directory

    Args:
        name_dir (str): Path of the directory
        parents (bool, optional): Equivalent of -p option of mkdir. Defaults to True.
        force (bool, optional): Ignores FileExistsError. Defaults to True.
    """
    Path(name_dir).mkdir(parents=parents, exist_ok=force)
