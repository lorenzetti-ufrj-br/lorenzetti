#!/bin/bash
#SBATCH --job-name=zee_100ev_10jobs
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=zee_100ev_10jobs/logs/slurm/slurm_%A_%a.out
#SBATCH --error=zee_100ev_10jobs/logs/slurm/slurm_%A_%a.err

set -euo pipefail
singularity exec --bind /mnt/shared:/mnt/shared "/mnt/shared/storage03/projects/cern/lorenzetti/images/lorenzetti_latest.sif" bash -c "
  set -euo pipefail
  source /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build/lzt_setup.sh
  prod_worker.py --config zee_100ev_10jobs/campaign.yaml --task-id ${SLURM_ARRAY_TASK_ID}
"
