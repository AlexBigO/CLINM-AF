# Simulation

There are 2 simulation scripts:
- `sim_primary.py`: primary source + target + watercube
- `sim_secondary.py`: secondary sources (using real data energy spectra) + watercube (hybrid simulation)

*Note: both scripts require a configuration file that is identical! This file, among other things, contains an entry called `config_id` that is used to distinguish different configurations and that is used to produced the names of the output directories of the simulations.*

## Run nominal simulation

Modify the configuration file (called `cfg_sim.yml` here) according to your situation and run: 

```
python3 sim_primary.py cfg_sim.yml
```

This will produce an output directory (name defined automatically from configuration elements).

## Run the hybrid simulation

1. Make the sources of secondary particles

This requires to run a separate script with the associated config file:
```
python3 make_secondary_source.py cfg_make_secondary_source.yml
```

This will produde a YAML file containing all the relevant information to create a histogram source (in space and energy) inside a GATE simulation.

2. Run the script as follows:
```
python3 sim_secondary.py cfg_sim.yml
```

*Note: the config file must be the same as the one used for the nominal simulation.*


