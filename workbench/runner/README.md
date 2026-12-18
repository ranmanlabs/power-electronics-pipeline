# OpenMagnetics runner

Runs a job file from the Aux Supply Workbench through PyOpenMagnetics and writes a result file the workbench can read.

    pip install PyOpenMagnetics
    python om_runner.py job.json                 # writes job.result.json, about a minute with the core search
    python om_runner.py job.json --no-advise     # inductance, turns ratio and currents only, a few seconds

1. In the workbench, open Magnetics hand-off and copy the job into a file called job.json.
2. Run the command above in the folder that holds both files.
3. Load job.result.json on the same tab.

Tested with PyOpenMagnetics 1.7.44 on Python 3. A harmless "[Kirchhoff] deprecated" notice may print.
The result echoes the job it was made from, so the workbench can tell when the study has changed since.
The runner does not report the adviser's own inductance for each candidate yet (the field comes back empty).
