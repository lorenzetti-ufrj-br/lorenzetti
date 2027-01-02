#!/bin/bash
#SBATCH --job-name=mc27_zee_100k
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=5
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --output=mc27_zee_100k/logs/slurm/slurm_%A_%a.out
#SBATCH --error=mc27_zee_100k/logs/slurm/slurm_%A_%a.err

set -euo pipefail
singularity exec --bind /mnt/shared:/mnt/shared "/mnt/shared/storage03/projects/cern/lorenzetti/images/lorenzetti_latest.sif" bash -c "
  set -euo pipefail
  source /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build/lzt_setup.sh
  prod_worker.py --config mc27_zee_100k/campaign.yaml --task-id ${SLURM_ARRAY_TASK_ID}
"
