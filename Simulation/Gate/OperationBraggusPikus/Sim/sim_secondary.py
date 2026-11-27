"""
file: sim_secondary.py
brief:
usage: python3 sim_secondary.py
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from argparse import ArgumentParser
import numpy as np
from yaml import load, FullLoader, safe_load

from logger import Logger as LOG

try:
    import opengate as gate
except ModuleNotFoundError:
    LOG("Module 'opengate' is not installed. Please install it to run this script.", "FATAL")

# units
MM = gate.g4_units.mm
MUM = 1e-3 * MM
CM = gate.g4_units.cm
M = gate.g4_units.m
DEG = gate.g4_units.deg
MEV = gate.g4_units.MeV


# volume types
TYPE_BOX = "Box"
TYPE_TUBS = "Tubs"

# ids for 3D coordinates
IDX = 0
IDY = 1
IDZ = 2

# default name for the world volume
NAME_WORLD = "world"

# colors
TRANSPARENT = [1, 1, 1, 0]
RED = [1, 0, 0, 1]
GREEN = [0, 1, 0, 1]
BLUE = [0, 0, 1, 1]
CYAN = [0, 1, 1, 1]
YELLOW = [1, 1, 0, 1]


def set_actors(sim: gate.Simulation, nlayers: int, prefix_ofile: str):
    """
    Helper method to set the actors of the simulation

    Parameters
    ------------------------------------------------
    - sim: gate.Simulation
        The gate simulation object

    - name_ofile: str
        Name of the output (.root) file
    """

    # common parameters
    digi_attributes: list = [
        "TotalEnergyDeposit",
        "KineticEnergy",
        "RunID",
        "ThreadID",
        "TrackID",
        "EventID",
        "PostPosition",
        "PreStepUniqueVolumeID",
        "GlobalTime",
        "ParticleName",
        "PDGCode",
        "ParentID",
    ]

    digi_adder_policy: str = "EnergyWeightedCentroidPosition"

    for ilayer in range(nlayers):
        name_ofile = prefix_ofile.replace(".root", f"_{ilayer}.root")
        hits = sim.add_actor("DigitizerHitsCollectionActor", name=f"HitsWaterLayer_{ilayer}")
        hits.attached_to = f"WaterLayer_{ilayer}"
        hits.output_filename = name_ofile
        hits.attributes = digi_attributes

        hits_adder = sim.add_actor("DigitizerAdderActor", name=f"HitsAdderWaterLayer_{ilayer}")
        hits_adder.input_digi_collection = f"HitsWaterLayer_{ilayer}"
        hits_adder.group_volume = f"WaterLayer_{ilayer}"
        hits_adder.output_filename = name_ofile
        hits_adder.policy = digi_adder_policy


def get_converted_to_deg(angle_bin_edges: list) -> list:
    return (np.array(angle_bin_edges) * DEG).tolist()


def get_converted_to_mev(energy_bin_edges: list) -> list:
    return (np.array(energy_bin_edges) * MEV).tolist()


def main(
    name_config_file: str,
    use_dose_actor: bool = True,
    debug: bool = True,
) -> None:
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

    # configurables
    id_cfg: int = config["config_id"]
    visu: bool = config["sim"]["info"]["visu"]["activate"]
    nthreads: int = config["sim"]["info"]["nthreads"]
    size_waterbox = list(np.array(list(config["waterbox"]["size"].values())) * MM)
    n_dosimeters_for_profile = [1, 1, config["n_dosimeters"]["for_profile"]["z"]]
    n_dosimeters_for_3d_map = list(config["n_dosimeters"]["for_3d_map"].values())
    physics_list_name = config["physics_list"]

    label_simu: str = "secondary"
    dir_output: str = (
        "output_sim_" + label_simu + "_" + physics_list_name + "_config_" + f"{id_cfg}"
    )

    dist_source_waterbox: float = 0 * MM
    n_source: int = config["sim"]["secondary"]["ntot"]

    # create simulation object
    sim: gate.Simulation = gate.Simulation()

    # import materials definitions
    sim.volume_manager.add_material_database("../../MaterialsCLINM.db")

    # ui
    # sim.verbose_level = gate.logger.RUN  # DEBUG
    # sim.running_verbose_level = gate.logger.RUN
    sim.g4_verbose = False
    sim.g4_verbose_level = 0  # 1
    sim.visu = visu
    if sim.visu:
        n_source = 10
    sim.visu_type = config["sim"]["info"]["visu"]["type"]
    sim.random_engine = "MersenneTwister"
    sim.random_seed = "auto"
    sim.output_dir = dir_output

    ui = sim.user_info
    ui.number_of_threads = nthreads

    # volumes
    world = sim.world
    world.material = "G4_Galactic"
    world.color = TRANSPARENT

    # source
    cfg_source: dict = {}
    name_source_config_file: str = config["sim"]["secondary"]["cfg_source"]
    with open(name_source_config_file, "r", encoding="utf-8") as file:
        cfg_source = safe_load(file)

    z_values: list = config["sim"]["secondary"]["Z_values"]
    a_values: list = config["sim"]["secondary"]["A_values"]

    alpha_correction: int = config["sim"]["secondary"]["alpha_correction"]

    # correct the weights when applying alpha_correction
    zweights = {}
    zweights_for_alpha_correction = {}
    for z in z_values:
        zweights[f"Z{z}"] = cfg_source[f"Z{z}"]["zweight"]
        if z != 2:
            zweights_for_alpha_correction[f"Z{z}"] = cfg_source[f"Z{z}"]["zweight"]

    helium_weight = zweights["Z2"]
    total_zweight_wo_helium = sum(zweights_for_alpha_correction.values())
    for key, _ in zweights_for_alpha_correction.items():
        zweights_for_alpha_correction[key] /= total_zweight_wo_helium

    if alpha_correction > 1:
        for key, _ in zweights.items():
            if "2" in key:
                zweights[key] *= alpha_correction
                continue
            zweights[key] -= (
                helium_weight * zweights_for_alpha_correction[key] * (alpha_correction - 1)
            )

    for z, a in zip(z_values, a_values):
        if sim.visu:
            zweights[f"Z{z}"] = 1
            if z != 1:
                continue
        source = sim.add_source("GenericSource", f"SourceZ{z}")
        source.position.type = "disc"
        source.position.radius = 0  # Forces the base shape down to a single point (for gaussian)
        source.position.sigma_x = cfg_source[f"Z{z}"]["x_std"] * MM
        source.position.sigma_y = cfg_source[f"Z{z}"]["y_std"] * MM
        x_mean = cfg_source[f"Z{z}"]["x_mean"] * MM
        y_mean = cfg_source[f"Z{z}"]["y_mean"] * MM
        source.position.translation = [x_mean, y_mean, 0]  # + target.size[IDZ])]
        source.direction.type = "histogram"
        source.direction.histogram_theta_weights = cfg_source[f"Z{z}"]["theta_weights"]
        source.direction.histogram_theta_angles = get_converted_to_deg(
            cfg_source[f"Z{z}"]["theta_bin_edges"]
        )
        source.direction.histogram_phi_weights = cfg_source[f"Z{z}"]["phi_weights"]
        source.direction.histogram_phi_angles = get_converted_to_deg(
            cfg_source[f"Z{z}"]["phi_bin_edges"]
        )
        if z == 1:
            source.particle = "proton"
        else:
            source.particle = "ion"
            source.ion.Z = z
            source.ion.A = a
            source.ion.Q = z
            source.ion.E = 0

        source.energy.type = "spectrum_histogram"
        energy_spectrum_energy_bin_edges = get_converted_to_mev(
            cfg_source[f"Z{z}"]["energy_bin_edges"]
        )

        if alpha_correction > 1 and z == 2:
            LOG(f"Applying alpha correction with factor: {alpha_correction}", "INFO")
            energy_spectrum_energy_bin_edges = (
                np.array(energy_spectrum_energy_bin_edges) / alpha_correction
            ).tolist()

        source.energy.spectrum_energy_bin_edges = energy_spectrum_energy_bin_edges
        source.energy.spectrum_weights = cfg_source[f"Z{z}"]["energy_weights"]

        source.n = int(zweights[f"Z{z}"] * n_source / ui.number_of_threads)

    # actors

    # dose actor
    if use_dose_actor:
        LOG("Using DoseActor!", "INFO")
        # waterbox
        waterbox = sim.add_volume("Box", name="Waterbox")
        waterbox.mother = NAME_WORLD
        waterbox.material = "G4_WATER"
        waterbox.size = size_waterbox
        waterbox.translation = [
            0,
            0,
            dist_source_waterbox + 0.5 * waterbox.size[IDZ],
        ]
        waterbox.color = CYAN
        depth_dose = sim.add_actor("DoseActor", "doseWaterbox")
        depth_dose.attached_to = "Waterbox"
        depth_dose.output_filename = f"alpha_corr_{alpha_correction}.mhd"
        # profile
        spacing = []
        for i, n_dosimeter in enumerate(n_dosimeters_for_profile):
            spacing.append(waterbox.size[i] / n_dosimeter)

        depth_dose.spacing = spacing
        depth_dose.size = n_dosimeters_for_profile
        depth_dose.dose.active = True
        depth_dose.dose_uncertainty.active = True
        depth_dose.edep.active = True
        depth_dose.edep_uncertainty.active = True
        # LET actor
        let_actor = sim.add_actor("LETActor", "letWaterbox")
        let_actor.attached_to = waterbox.name
        let_actor.output_filename = f"alpha_corr_{alpha_correction}.mhd"
        let_actor.spacing = spacing
        let_actor.size = n_dosimeters_for_profile
        let_actor.hit_type = "random"
        let_actor.averaging_method = "dose_average"

        # dose map
        dose_map = sim.add_actor("DoseActor", "doseMapWaterbox")
        dose_map.attached_to = waterbox.name
        dose_map.output_filename = f"map_alpha_corr_{alpha_correction}.mhd"
        spacing = []
        for i, n_dosimeter in enumerate(n_dosimeters_for_3d_map):
            spacing.append(waterbox.size[i] / n_dosimeter)
        dose_map.spacing = spacing
        dose_map.size = n_dosimeters_for_3d_map
        dose_map.dose.active = True
        dose_map.dose_uncertainty.active = True
        dose_map.edep_uncertainty.active = True
    else:  # FIXME deprecated
        LOG("Using Digitizer actors", "INFO")
        # define a series of waterbox volumes
        water_layers: list = []
        # width of one water layer
        dx: float = 10 * CM
        dy: float = 10 * CM
        dz: float = 1 * MM
        z_length: float = 10 * CM
        nlayers = int(z_length / dz)
        position = dist_source_waterbox
        for ilayer in range(nlayers):
            water_layers.append(sim.add_volume("Box", name=f"WaterLayer_{ilayer}"))
            water_layers[-1].mother = NAME_WORLD
            water_layers[-1].material = "G4_WATER"
            water_layers[-1].size = [dx, dy, dz]
            if ilayer == 0:
                position += 0.5 * dz
            else:
                position += dz

            water_layers[-1].translation = [0, 0, position]
            water_layers[-1].color = CYAN

        # define digitizer actors
        prefix_ofile: str = f"HitsWater_alpha_corr_{alpha_correction}.root"
        set_actors(sim, nlayers, prefix_ofile)

    # physics list
    sim.physics_manager.physics_list_name = physics_list_name

    # run simulation
    if sim.visu and sim.visu_type == "qt":
        sim.g4_commands_after_init.append("/vis/geometry/set/forceSolid all")
    sim.run()


if __name__ == "__main__":
    USE_DOSE_ACTOR: bool = True

    parser = ArgumentParser(description="Arguments")
    parser.add_argument("name_config_file", metavar="text")
    args = parser.parse_args()
    DEBUG: bool = True
    main(args.name_config_file, USE_DOSE_ACTOR, DEBUG)
