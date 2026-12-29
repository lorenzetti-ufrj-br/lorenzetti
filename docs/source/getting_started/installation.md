# Installation

Lorenzetti is distributed with pre-built **Singularity/Apptainer** and **Docker** images containing all HEP dependencies (ROOT, Geant4, Pythia8, HepMC3, FastJet, Apache Arrow/Parquet).

## 1. Singularity / Apptainer (Recommended for HPC)

```bash
singularity pull docker://lorenzetti/lorenzetti:latest
singularity shell lorenzetti_latest.sif
```

## 2. Docker

```bash
docker run -it --rm \
  -v "$PWD:/workspace" \
  -w /workspace \
  lorenzetti/lorenzetti:latest
```

> **Apple Silicon (macOS):** Use OrbStack with Rosetta 2 emulation enabled and pass `--platform linux/amd64` to `docker run`.

## 3. Build from Source

Inside the container shell:

```bash
git clone https://github.com/lorenzetti-ufrj-br/lorenzetti.git
cd lorenzetti
make
source build/lzt_setup.sh
```

Lightweight geometry JSONs, pulse shapes (`pulse_lar.dat`, `pulse_tile.dat`), and EMEC/FCal tables are versioned locally in `geometry/GALTIC/data/` and `geometry/ATLAS/data/` (zero internet required during build).

### Optional: Full ATLAS Run 4 GeoModel Support

```bash
bash geometry/ATLAS/scripts/build_geomodel.sh ~/geomodel
export GEOMODEL_DIR=~/geomodel
make
source build/lzt_setup.sh
```
