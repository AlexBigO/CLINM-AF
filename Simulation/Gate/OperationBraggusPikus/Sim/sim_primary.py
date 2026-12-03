"""
file: sim_primary.py
brief:
usage: python3 sim_primary.py cfg.yml
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from argparse import ArgumentParser
import numpy as np
from yaml import load, FullLoader

from logger import Logger as LOG

try:
    import opengate as gate
except ModuleNotFoundError:
    print("Module 'opengate' is not installed. Please install it to run this script.")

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


# pylint:disable=too-many-locals, too-many-statements
def main(name_config_file: str, use_dose_actor: bool = True, debug: bool = True) -> None:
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
    n_source: int = config["sim"]["beam"]["n_source"]
    energy_beam = config["sim"]["beam"]["e_beam"] * MEV  # in MeV/u
    visu: bool = config["sim"]["info"]["visu"]["activate"]
    nthreads: int = config["sim"]["info"]["nthreads"]
    size_waterbox = list(np.array(list(config["waterbox"]["size"].values())) * MM)
    n_dosimeters_for_profile = [1, 1, config["n_dosimeters"]["for_profile"]["z"]]
    n_dosimeters_for_3d_map = list(config["n_dosimeters"]["for_3d_map"].values())
    physics_list_name = config["physics_list"]

    label_simu: str = "primary"
    dir_output: str = (
        "output_sim_" + label_simu + "_" + physics_list_name + "_config_" + f"{id_cfg}"
    )
    dist_source_target: float = 30 * CM
    dist_target_waterbox: float = 0 * MM  # waterbox right after target exit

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
    # target
    target = sim.add_volume("Box", name="Target")
    target.mother = NAME_WORLD
    target.size = [6 * CM, 6 * CM, 23.0 * CM]
    # put the target end at z = 0
    target.translation = [0, 0, -0.5 * target.size[IDZ]]
    target.material = "RW3"
    target.color = [1, 1, 1, 0.2]
    # vol_phsp
    vol_phsp = sim.add_volume("Box", name="VolPhsp")
    vol_phsp.material = "G4_Galactic"
    vol_phsp.size = [target.size[IDX], target.size[IDY], 0.1 * MUM]
    vol_phsp.translation = [0, 0, 0.5 * vol_phsp.size[IDZ]]

    # source
    source = sim.add_source("GenericSource", name="Source")
    # source.particle = "proton"
    # source.energy.mono = energy_beam
    source.particle = "ion"
    z: int = 6
    source.ion.Z = z
    source.ion.A = 2 * z
    source.ion.Q = z
    source.ion.E = 0
    source.energy.mono = energy_beam * source.ion.A  # in MeV, not in MeV/u !
    source.energy.type = "gauss"
    source.energy.sigma_gauss = 0.1 * MEV  # FIXME
    source.position.type = "disc"
    source.position.radius = 0  # forces the base shape down to a single point
    source.position.sigma_x = 2.9 * MM  # values taken from FOOT beam monitor (order of magnitude)
    source.position.sigma_y = 3.5 * MM
    # source.position.center = [0, 0, 0]
    source.position.translation = [0, 0, -(dist_source_target)]  # + target.size[IDZ])]
    source.direction.type = "momentum"
    source.direction.momentum = [0, 0, 1]
    source.n = int(n_source / ui.number_of_threads)

    # actors
    if use_dose_actor:
        # waterbox
        waterbox = sim.add_volume("Box", name="Waterbox")
        waterbox.mother = NAME_WORLD
        waterbox.material = "G4_WATER"
        waterbox.size = size_waterbox
        waterbox.translation = [
            0,
            0,
            dist_target_waterbox + vol_phsp.size[IDZ] + 0.5 * waterbox.size[IDZ],
        ]
        waterbox.color = CYAN
        # dose actor
        depth_dose = sim.add_actor("DoseActor", "doseWaterbox")
        depth_dose.attached_to = "Waterbox"
        depth_dose.output_filename = f"with_{label_simu}.mhd"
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
        let_actor.output_filename = f"with_{label_simu}.mhd"
        let_actor.spacing = spacing
        let_actor.size = n_dosimeters_for_profile
        let_actor.hit_type = "random"
        let_actor.averaging_method = "dose_average"

        # dose map
        dose_map = sim.add_actor("DoseActor", "doseMapWaterbox")
        dose_map.attached_to = waterbox.name
        dose_map.output_filename = "map_with_primary.mhd"
        spacing = []
        for i, n_dosimeter in enumerate(n_dosimeters_for_3d_map):
            spacing.append(waterbox.size[i] / n_dosimeter)
        dose_map.spacing = spacing
        dose_map.size = n_dosimeters_for_3d_map
        dose_map.dose.active = True
        dose_map.dose_uncertainty.active = True

    else:  # FIXME deprecated
        print("Using Digitizer actors")
        # define a series of waterbox volumes
        water_layers: list = []
        # width of one water layer
        dx: float = 10 * CM
        dy: float = 10 * CM
        dz: float = 1 * MM
        z_length: float = 10 * CM
        nlayers = int(z_length / dz)
        position = dist_target_waterbox
        for ilayer in range(nlayers):
            water_layers.append(sim.add_volume("Box", name=f"WaterLayer_{ilayer}"))
            water_layers[-1].mother = NAME_WORLD
            water_layers[-1].material = "G4_WATER"
            water_layers[-1].size = [dx, dy, dz]
            if ilayer == 0:
                position += 0.5 * dz
            else:
                position += dz  # FIXME dz

            water_layers[-1].translation = [0, 0, position]
            water_layers[-1].color = CYAN

        # define digitizer actors
        prefix_ofile: str = "HitsWater.root"
        set_actors(sim, nlayers, prefix_ofile)

    # phase space actor
    phsp = sim.add_actor("PhaseSpaceActor", name="PhspActor")
    phsp.attached_to = vol_phsp.name
    phsp.output_filename = "phsp.root"
    phsp.attributes = [
        "KineticEnergy",
        "RunID",
        "ThreadID",
        "TrackID",
        "EventID",
        "Weight",
        "PostPosition",
        "PrePosition",
        "ParticleName",
        "ParentParticleName",
        "TrackVertexPosition",
        "TrackVertexMomentumDirection",
        "PreDirection",
        "PostDirection",
        "TimeFromBeginOfEvent",
        "GlobalTime",
        "LocalTime",
        "EventPosition",
        "PDGCode",
    ]

    phsp.steps_to_store = (
        "entering first"  # stores information only when particle enters the waterbox
    )

    # physics list
    sim.physics_manager.physics_list_name = physics_list_name

    # run simulation
    if sim.visu and sim.visu_type == "qt":
        sim.g4_commands_after_init.append("/vis/geometry/set/forceSolid all")
    sim.run()


if __name__ == "__main__":
    USE_DOSE_ACTOR: bool = True

    parser = ArgumentParser(description="Arguments")
    parser.add_argument("name_config_file", metavar="text", default="config.yaml")
    args = parser.parse_args()
    DEBUG: bool = True
    main(args.name_config_file, USE_DOSE_ACTOR, DEBUG)
