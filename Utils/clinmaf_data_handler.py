"""
file: clinmaf_data_handler.py
brief: Module with helper methods for handling data during analysis
author:
"""

from sys import exit as sys_exit

from logger import Logger as LOG

try:
    import uproot
except ModuleNotFoundError:
    print("Module 'uproot' is not installed. Please install it to run this script.")

try:
    import pandas as pd
except ModuleNotFoundError:
    print("Module 'pandas' is not installed. Please install it to run this script.")


def get_df_from_rootfile(
    name_file: str,
    name_trees: str | list[str],
    name_branches: None | list[str] | list[list[str]] = None,
) -> pd.DataFrame | list[pd.DataFrame]:
    """
    Helper function to convert a TTree inside a .root file into a pandas dataframe

    Parameters
    ------------------------------------------------
    name_file: str
        Name of input .root file

    name_tree: str
        Name of TTree one wants to open

    name_branches: None | list[str]
        Name of TBranch objects one wants to retrieve. Select None if one wants all branches.
    """

    # retrieve only one TTree
    if not isinstance(name_trees, list):
        return uproot.open(name_file)[name_trees].arrays(name_branches, library="pd")

    if isinstance(name_branches, list):
        if not isinstance(name_branches[0], list):
            print("name_branches should be a list of list, as name_trees is a list!")
            sys_exit(1)

    # retrieve information
    dfs: list[pd.DataFrame] = []
    with uproot.open(name_file) as file:
        if name_branches is not None:
            for name_tree, name_brches in zip(name_trees, name_branches):
                tree = file[name_tree]
                arrays = tree.arrays(name_brches, library="np")
                dfs.append(pd.DataFrame(arrays))
        else:
            for name_tree in name_trees:
                tree = file[name_tree]
                arrays = tree.arrays(name_branches, library="np")
                dfs.append(pd.DataFrame(arrays))
    return dfs


def snapshot(
    name_file: str,
    name_tree: str,
    df: pd.DataFrame,
    opt: str = "recreate",
    types_branch: dict | None = None,
) -> None:
    """Helper function to write a df as a TTree into a .root file

    Parameters
    ------------------------------------------------
    name_file: str
        Name of output .root file

    name_tree: str
        Name of TTree one wants to create and write

    df: pd.DataFrame
        The dataframe one wants to save in a TTree

    opt: str
        Writing option. Default is 'recreate'. Possible values: 'recreate', 'create', 'update'

    types_branch: dict | None
        Types of the branches of the TTree.
        Default is None, meaning the type is deduced automatically from df.
    """

    if opt not in ["create", "recreate", "update"]:
        LOG(
            f'{opt} is not in the list of possible options ["create", "recreate", "update"]',
            "FATAL",
        )

    if types_branch is None:
        # get the type of every column of the dataframe
        types_branch: dict = df.dtypes.to_dict()
    # set the writing mode
    if opt == "recreate":
        with uproot.recreate(name_file) as file:
            tree = file.mktree(name_tree, types_branch)  # create an empty TTree
            tree.extend(df.to_dict(orient="list"))  # fill the TTree
    elif opt == "update":
        with uproot.update(name_file) as file:
            tree = file.mktree(name_tree, types_branch)  # create an empty TTree
            tree.extend(df.to_dict(orient="list"))  # fill the TTree
    else:
        with uproot.create(name_file) as file:
            tree = file.mktree(name_tree, types_branch)  # create an empty TTree
            tree.extend(df.to_dict(orient="list"))  # fill the TTree
