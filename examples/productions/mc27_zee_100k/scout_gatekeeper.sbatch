#!/bin/bash
#SBATCH --job-name=mc27_zee_100k_gate
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=512M
#SBATCH --time=00:05:00
#SBATCH --output=mc27_zee_100k/logs/slurm/gatekeeper_%j.out
#SBATCH --error=mc27_zee_100k/logs/slurm/gatekeeper_%j.err

set -euo pipefail
export PYTHONPATH=/home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build/python:${PYTHONPATH:-}
/home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build/venv_prod/bin/python3 /home/joao.pinto/git_repos/LORENZETTI/lorenzetti/build/scripts/reco/prod_manager.py gatekeeper mc27_zee_100k --scout-jobs 2 --min-pass-rate 0.8 --max-concurrent 100
