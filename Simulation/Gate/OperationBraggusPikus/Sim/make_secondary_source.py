"""
file: make_secondary_source.py
brief: Script to produce configuration for source histogram in GATE simulation
usage: python3 make_secondary_source.py cfg.yml
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from argparse import ArgumentParser
from yaml import load, FullLoader
import yaml
import pandas as pd
import numpy as np
import uproot
import matplotlib.pyplot as plt
import ROOT as r
from logger import Logger as LOG
from clinmaf_fstream_utils import read_path


def main(name_config_file: str, debug: bool) -> None:
    """
    Main function

    Parameters
    ------------------------------------------------
    - debug: bool
        Switch for debugging
    """
    if debug:
        LOG("Debug mode activated!", "DEBUG")

    # import configuration
    config: dict = {}
    with open(name_config_file, "r", encoding="utf-8") as yml_config_file:
        config = load(yml_config_file, FullLoader)

    name_infile: str = read_path(config["data"]["file"])
    prefix_name_tree: str = config["data"]["tree"]
    name_branch: list = config["data"]["branch"]
    n_species: int = config["data"]["n_species"]
    name_sim_file: str = read_path(config["sim"]["file"])
    name_ofile: str = read_path(config["output"]["file"])

    dict_particles: dict = {}

    dfs: list = []
    hists = []
    with uproot.open(name_infile) as file:
        for i in range(1, n_species + 1):
            name_tree: str = prefix_name_tree + f"{i}"
            tree: uproot.TTree = file[name_tree]
            df = tree.arrays([name_branch], library="pd")
            dict_particles[f"weight_Z{i}"] = [len(df)]
            dfs.append(df)

            # hists
            hist = file[f"hEZ{i}"]
            hists.append(hist)

    # handle 12C
    use_levana_data: bool = False  # FIXME deprecated
    if use_levana_data:
        e_weights_12c = hists[5].to_numpy()[0]
        e_bin_edges_12c = hists[5].to_numpy()[1]
        print(e_bin_edges_12c)
        loc_peak = np.argmax(e_weights_12c)
        print(loc_peak)
        print(e_bin_edges_12c[loc_peak])

        e_peak_wanted = 126.5 * 12
        e_bin_edges_12c += e_peak_wanted - e_bin_edges_12c[loc_peak]

    use_mc_data: bool = True
    if use_mc_data:
        name_tree: str = "PhspActor"
        with uproot.open(name_sim_file) as file:
            tree = file[name_tree]
            arrays = tree.arrays(library="np")
            df = pd.DataFrame(arrays)

        df_12c = df.query("ParticleName == 'C12'")  # and KineticEnergy > 1000")
        energies = df_12c["KineticEnergy"]

        e_weights_12c, e_bin_edges_12c = np.histogram(energies.to_numpy(), bins=200, density=True)

    if use_mc_data and use_levana_data:
        LOG("Cannot use real and MC data simultaneously!", "FATAL")

    dico = {}
    for i, hist in enumerate(hists):
        iz = i + 1

        dico[f"Z{iz}"] = {
            "energy_bin_edges": hist.to_numpy()[1].tolist(),
            "energy_weights": hist.to_numpy()[0].tolist(),
            "zweight": 1.0,
        }
        if iz == 6 and (use_levana_data or use_mc_data):
            dico[f"Z{iz}"]["energy_bin_edges"] = e_bin_edges_12c.tolist()
            dico[f"Z{iz}"]["energy_weights"] = e_weights_12c.tolist()
    # compute weights
    df_particles: pd.DataFrame = pd.DataFrame.from_dict(dict_particles)
    ntot: int = df_particles.sum(axis=1)[0]
    df_particles = df_particles.div(ntot, axis=0)

    for i, col in enumerate(df_particles.columns):
        iz = i + 1
        dico[f"Z{iz}"]["zweight"] = float(df_particles.iloc[0][col])

    # add dispersion
    name_phsp_file: str = name_sim_file
    name_phsp_tree: str = "PhspActor"
    name_branches: list = [
        "ParticleName",
        "PDGCode",
        "PreDirection_X",
        "PreDirection_Y",
        "PreDirection_Z",
        "PrePosition_X",
        "PrePosition_Y",
    ]
    with uproot.open(name_phsp_file) as file:
        tree: uproot.TTree = file[name_phsp_tree]
        df_phsp = tree.arrays(name_branches, library="pd")

    # theta = arccos(-z) (for GATE)
    df_phsp["Theta"] = np.rad2deg(np.arccos(-df_phsp["PreDirection_Z"]))
    # phi = atan2(-y / -z) (for GATE)
    df_phsp["Phi"] = 180 + np.rad2deg(
        np.atan2(-df_phsp["PreDirection_Y"], -df_phsp["PreDirection_X"])
    )

    particle_names = config["data"]["particle_names"]

    for i, particle_name in enumerate(particle_names):
        z = i + 1
        LOG(f"Z = {z}", "INFO")
        df_phsp_particle = df_phsp.query(f"ParticleName == '{particle_name}'")

        theta_weights, theta_bin_edges = np.histogram(
            df_phsp_particle["Theta"].to_numpy(), bins=300
        )
        phi_weights, phi_bin_edges = np.histogram(df_phsp_particle["Phi"].to_numpy(), bins=300)
        dico[f"Z{z}"]["theta_bin_edges"] = theta_bin_edges.tolist()
        dico[f"Z{z}"]["theta_weights"] = theta_weights.tolist()
        dico[f"Z{z}"]["phi_bin_edges"] = phi_bin_edges.tolist()
        dico[f"Z{z}"]["phi_weights"] = phi_weights.tolist()

        # # check directions
        # diry_weights, diry_bin_edges = np.histogram(
        #     df_phsp_particle["PreDirection_Y"].to_numpy(), bins=100
        # )

        widths = np.diff(phi_bin_edges)
        lefts = phi_bin_edges[:-1]  # left edges of each bin

        show_phi_distri: bool = False
        if show_phi_distri:
            plt.figure(figsize=(6, 4))
            plt.bar(
                lefts,
                phi_weights,
                width=widths,
                align="edge",  # aligns the bar's left side with `lefts`
                edgecolor="black",
                color="steelblue",
                linewidth=0.8,
            )

            plt.xlabel(f"Phi of Z{z}")
            plt.ylabel("Weight")
            plt.title("Histogram from bin edges + weights")
            plt.grid(axis="y", alpha=0.3)
            plt.show()

        # position
        x_distri = df_phsp_particle["PrePosition_X"].to_numpy()
        y_distri = df_phsp_particle["PrePosition_Y"].to_numpy()

        # fill dictionary
        dico[f"Z{z}"]["x_mean"] = float(np.mean(x_distri))
        dico[f"Z{z}"]["x_std"] = float(np.std(x_distri))
        dico[f"Z{z}"]["y_mean"] = float(np.mean(y_distri))
        dico[f"Z{z}"]["y_std"] = float(np.std(y_distri))

    # save config in YAML file
    with open(name_ofile, "w", encoding="utf-8") as file:
        yaml.dump(dico, file)

    # TODO visualise 12C histogram
    visu_hist: bool = False
    z_visu: int = 6
    if visu_hist:
        bin_weights = dico[f"Z{z_visu}"]["energy_weights"]
        print(f"bin weights: {bin_weights}")
        bin_edges = np.array(dico[f"Z{z_visu}"]["energy_bin_edges"])
        nbins = len(bin_edges) - 1
        h_config = ("aha", "; Energy (MeV); counts", nbins, bin_edges)

        hist = r.TH1D(*h_config)
        for ibin, weight in enumerate(bin_weights):  # in range(hist.GetXaxis().GetNbins()):
            hist.SetBinContent(ibin + 1, weight)
            hist.SetBinError(ibin + 1, 0)
        hist.SetDirectory(0)

        c = r.TCanvas("c", "c", 800, 800)
        hist.Draw("ehist")
        c.Update()
        input("Press enter")

    # # FIXME deprecated
    # # store weights in a TTree
    # name_ofile: str = "z_weights.root"
    # name_otree: str = "tree"
    # types_branch: dict = df_particles.dtypes.to_dict()
    # with uproot.recreate(name_ofile) as ofile:
    #     tree: uproot.TTree = ofile.mktree(name_otree, types_branch)
    #     tree.extend(df_particles.to_dict(orient="list"))


if __name__ == "__main__":
    DEBUG: bool = True
    parser = ArgumentParser(description="Arguments")
    parser.add_argument("name_cfg_file", metavar="text", help="Configuration file")

    args = parser.parse_args()

    NAME_OFILE: str = "cfg_source_from_fragments_Run28_CNAO_0523.yml"
    main(args.name_cfg_file, DEBUG)
