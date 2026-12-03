# Delta E-E telescope

## Run simulations

### Run a single simulation

The main simulation script is `simulation.py`:
```
python3 simulation.py cfg_simulation_example.yml
```
where `cfg_simulation_example.yml` is an example of configuration file that needs to be adapted to your own situation.

*Careful: the bi-gaussian configuration is set for CNAO cbeam.*

### Run in parallel

The script `run_simulation_jobs.py` allows you to create and run a shell script that will run `NJOBS` (5 in the example below) times the script `simulation.py`:
```
NJOBS=5
python3 run_simulation_jobs.py $NJOBS --id_start_job 1
```

This will produce `NJOBS` output `.root` files and also log files for every ID (from 1 to 5 here).


*Note: the optional argumant `id_start_job` sets the starting ID of the run. It is 1 by default but this is particularly handy when you start new runs. Let's say you already ran 5 jobs. Then you have output files with ID from 1 to 5. If you want to launch new jobs without erasing your previous files, you just set `id_start_job` to 6 and it will produce new output files with ID starting at 6 (ant not at 1)!*

## Process simulation output

See the `README.md` file in the `Gate/` folder.


# Workflow example

This example is on the Run28 of CNAO 0523 campaign.

## Generate simulated data

```
cd $CLINMAF/Simulation/Gate/DeltaE_E_Telescope/ # this folder
python3 run_simulation_jobs.py ./ConfigFiles/GenSimData/CNAO_0523/config_gen_sim_CNAO0523_Run28.yml 5 --id_start_job 1
```

## Process the output

```
cd $CLINMAF/Simulation/Gate/
python3 process_sim_data.py DeltaE_E_Telescope/ConfigFiles/PostProdSimData/CNAO_0523/config_process_sim_data_CNAO0523_Run28.yml
```

*Note: this script also generates a shell script allowing to delete all the temporary files.*