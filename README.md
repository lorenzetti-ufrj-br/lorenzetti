<p align="center">
  <img src="docs/assets/logo.png" alt="Lorenzetti Framework" width="320" />
</p>

<p align="center">
  <a href="https://lorenzetti-ufrj-br.github.io/lorenzetti/"><img src="https://img.shields.io/badge/Docs-GitHub%20Pages-0d6efd?logo=readthedocs&logoColor=white" alt="Documentation" /></a>
  <a href="https://zenodo.org/badge/latestdoi/370090835"><img src="https://zenodo.org/badge/370090835.svg" alt="DOI" /></a>
  <a href="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/ci.yml"><img src="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/reco_sequence.yml"><img src="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/reco_sequence.yml/badge.svg" alt="Reco Sequence" /></a>
  <a href="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/physval_zee.yml"><img src="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/physval_zee.yml/badge.svg" alt="PhysVal Zee" /></a>
  <a href="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/physval_jf17.yml"><img src="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/physval_jf17.yml/badge.svg" alt="PhysVal JF17" /></a>
  <a href="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/pages.yml"><img src="https://github.com/lorenzetti-ufrj-br/lorenzetti/actions/workflows/pages.yml/badge.svg" alt="Pages" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPLv3-blue.svg" alt="License: GPL v3" /></a>
</p>

# Lorenzetti Framework

**Lorenzetti** is a modular High Energy Physics (HEP) simulation, digitization, and reconstruction framework designed for fast research and development in calorimeter signal processing, trigger algorithms, and machine learning applications.

Built upon **Geant4**, **Pythia8**, and **ROOT**, Lorenzetti models the complete calorimeter readout chain:
- **Primary particle generation** and kinematic filtering.
- **Geant4 shower evolution** in high-granularity detector media (Parametric GALTIC or realistic ATLAS Run 4 geometry).
- **Electronic pulse shaping** across bunch crossings and pileup overlay.
- **Signal reconstruction** via Optimal Filtering (OF/COF).
- **Topological clustering** and concentric shower ring extraction (Ringer).
- **Direct Parquet serialization** for seamless PyTorch and Pandas ML training pipelines.

---

## GALTIC v2 — Parametric Calorimeter

**GALTIC v2** (*General Argon Liquid and Tile Integrated Calorimeter*) is Lorenzetti's high-performance, overlap-free  calorimeter model with ATLAS-TDR-inspired multi-segment granularity (`EMB`, `TileCal`, `EMEC`, `HEC`), 100% declarative JSON specification, and interactive 3D/2D visualization via **GeoView**:

| 3D Detector View | Cutaway View |
| :---: | :---: |
| ![GALTIC v2 3D View](geometry/GALTIC/docs/view.png) | ![GALTIC v2 Cutaway View](geometry/GALTIC/docs/view_cut.png) |

---

## 🚀 Quick Start (Installation)

The recommended way to run Lorenzetti is via pre-built Singularity / Apptainer or Docker containers containing all HEP dependencies (ROOT, Geant4, Pythia8, HepMC3, FastJet).

### 1. Singularity / Apptainer (Recommended for HPC)

```bash
# Pull container image
singularity pull docker://lorenzetti/lorenzetti:latest

# Enter container shell
singularity shell lorenzetti_latest.sif
```

### 2. Docker

```bash
docker run -it --rm \
  -v "$PWD:/workspace" \
  -w /workspace \
  lorenzetti/lorenzetti:latest
```

> 💡 **Apple Silicon (macOS):** Use [OrbStack](https://orbstack.dev/) with Rosetta 2 emulation enabled, and pass `--platform linux/amd64` to `docker run`.

### 3. Build & Setup Environment

Inside the container shell:

```bash
git clone https://github.com/lorenzetti-ufrj-br/lorenzetti.git
cd lorenzetti
make
source build/lzt_setup.sh
```

*(Optional)* To enable full ATLAS Run 4 GeoModel support:
```bash
bash geometry/ATLAS/scripts/build_geomodel.sh ~/geomodel
export GEOMODEL_DIR=~/geomodel
make
source build/lzt_setup.sh
```

---

## 💻 Basic Commands

### ⚡ Complete End-to-End Validation Pipeline
Run the full simulation, pileup overlay, digitization, reconstruction, NTUPLE, and Parquet validation sequence with a single command:

```bash
make rtest
```

### 🔄 Step-by-Step CLI Transforms

The framework provides clean, declarative command-line interfaces for every stage of the HEP pipeline:

#### 1. Primary Event Generation (`EVT`)
Generate primary physics events with Pythia8 and kinematic filters:
```bash
# Z -> ee events:
gen_zee.py -o Zee.EVT.root --nov 100

# QCD Jets (JF17) in the barrel (|eta| < 1.4):
gen_jets.py -o JF17.EVT.root --nov 100 --eta-min 0.0 --eta-max 1.4

# Minimum-bias pileup events:
gen_minbias.py -o MinBias.EVT.root --nov 1000
```

#### 2. Geant4 Simulation (`simu_trf.py` — `EVT → HIT`)
Simulates energy depositions in calorimeter media:
```bash
# Parametric calorimeter geometry (GALTIC):
simu_trf.py -i input.EVT.root -o output.HIT.root --detector galtic -nt 4

# High-fidelity ATLAS Run 4 geometry (ATLAS):
simu_trf.py -i input.EVT.root -o output.HIT.root --detector atlas -nt 4
```

#### 3. Pileup Overlay (`merge_trf.py` — `HIT → HIT_Merged`)
*(Optional)* Overlay minimum-bias pileup hits onto signal events:
```bash
merge_trf.py -i output.HIT.root -p MinBias.HIT.root -o output.HIT_Merged.root --pileupAvg 60
```

#### 4. Digitization & Electronics (`digit_trf.py` — `HIT → ESD`)
Applies pulse shaping, electronic noise, and Optimal Filtering:
```bash
digit_trf.py -i output.HIT.root -o output.ESD.root --detector galtic
```

#### 5. Calorimeter Reconstruction (`reco_trf.py` — `ESD → AOD`)
Performs topological clustering, shower shapes, and Ringer concentric feature extraction:
```bash
reco_trf.py -i output.ESD.root -o output.AOD.root
```

#### 6. Ntuple & Parquet ML Export (`ntuple_trf.py` / `parquet_trf.py`)
Converts ROOT reconstruction tiers into flat ROOT ntuples or Apache Parquet for PyTorch / TensorFlow / Pandas:
```bash
ntuple_trf.py -i output.AOD.root -o output.NTUPLE.root
parquet_trf.py -i output.AOD.root -o output.parquet
```

---

## 🛠️ Advanced Commands

### ⏩ High-Throughput Parallel Execution (`-nw`)
Scale execution across multiple CPU cores using built-in multiprocessing workers (`-nw`) with automatic chunking and event merging:

```bash
# Run simulation across 8 worker processes with 2 threads each:
simu_trf.py -i input.EVT.root -o output.HIT.root --detector atlas -nw 8 -nt 2

# Limit total number of events processed:
simu_trf.py -i input.EVT.root -o output.HIT.root --detector atlas --nov 5000
```

### 🎛️ Dynamic Steering via Lifecycle Hooks (`--pre-init`, `--pre-exec`, `--post-exec`)
Every CLI transform (`simu_trf.py`, `merge_trf.py`, `digit_trf.py`, `reco_trf.py`, `ntuple_trf.py`, `parquet_trf.py`, `monitoring_trf.py`) supports `--pre-init`, `--pre-exec`, and `--post-exec` hooks — accepting either **inline Python** or a **`.py` script path**:

```bash
# 1. Inline Python overrides:
digit_trf.py -i input.HIT.root -o output.ESD.root \
  --pre-init "from CaloCellBuilder import CaloFlags; CaloFlags.DoCrossTalk = True; CaloFlags.ElectronicNoise = False"

# 2. Injecting Python script files (.py) at any stage:
simu_trf.py -i input.EVT.root -o output.HIT.root --detector galtic --version 2 \
  --pre-init my_pre_init.py \
  --pre-exec my_pre_exec.py \
  --post-exec my_post_exec.py

# 3. Works identically on reconstruction, ntuple, parquet, and monitoring transforms:
reco_trf.py -i output.ESD.root -o output.AOD.root \
  --pre-init "from CaloClusterBuilder import CaloClusterFlags; CaloClusterFlags.EtaWindow = 0.3" \
  --post-exec "print('Finished AOD:', output_file)"
```

*Example `my_pre_init.py`:*
```python
from CaloHitBuilder import CaloHitFlags
from magfield import MagFieldFlags

MagFieldFlags.Enable = True
CaloHitFlags.DoBirksLaw = True
CaloHitFlags.NeutronTimeCut = 150.0
```

### 📄 Batch Job Profiles via JSON (`--job-file`)
Persist and share reproducible execution configurations using JSON steering profiles:

```bash
simu_trf.py -i input.EVT.root -o output.HIT.root --job-file job_config.json
```

*Example `job_config.json`:*
```json
{
  "DetectorFlags": { "Version": "ATLAS" },
  "AtlasGeometryFlags": { "AtlasEmb": true, "TileAtlasRun4": true },
  "CaloHitFlags": { "DoBirksLaw": true, "NeutronTimeCut": 150.0 }
}
```

### ⏱️ Free-Running ATLAS HITS Generation
Write calorimeter hits formatted identically to official ATLAS Athena simulation (`CollectionTree` ntuple layout and ported EMEC charge collection):

```bash
simu_trf.py -i input.EVT.root -o output.HITS.root --detector atlas \
  --free-running-hits --free-running-atlas-format
```

### 🚀 SLURM Production & Web Viewers (`prod_manager.py`, `geoview.py`, `prodview.py`)

#### 1. SLURM Production Orchestrator (`prod_manager.py`)
Run large-scale HPC campaigns natively on the SLURM host (outside Singularity) while worker jobs execute inside the container:

```bash
# One-time host environment setup:
make prod_env
source build/lzt_prod_setup.sh

# Create or submit a campaign (see ready-to-run YAMLs in examples/productions/):
prod_manager.py init campaign.yaml --preset full
prod_manager.py submit examples/productions/zee_100ev_10jobs.yaml

# Check status, diagnose failures, or retry failed tasks:
prod_manager.py status   /path/to/campaign_out
prod_manager.py diagnose /path/to/campaign_out
prod_manager.py retry    /path/to/campaign_out
```

#### 2. GeoView — Interactive 3D/2D Detector & Event Visualizer (`geoview.py`)
Launch GeoView directly without passing a file and pick any geometry JSON from the built-in browser:

```bash
# Launch GeoView without a file (select geometry JSON in the UI):
geoview.py --port 8050

# Or load geometry and HIT/ESD events directly:
geoview.py -i build/data/GALTIC/galtic_v3_geometry.json -e output.HIT.root --port 8050

# Headless vector PDF/SVG/PNG export:
geoview.py -i build/data/GALTIC/galtic_v3_geometry.json --export-pdf rz_cut.pdf --view rz
```

#### 3. ProdView — BigPanDA-lite Production Monitor (`prodview.py`)
Launch ProdView without passing a directory and navigate to your campaigns folder in the UI:

```bash
# Launch ProdView without a directory (select campaign folder in the UI):
prodview.py --port 8060

# Equivalent via prod_manager.py (or passing a campaigns root folder):
prod_manager.py monitor --port 8060
```

---

## 🧪 Running Tests (Before Committing)

Before opening a Pull Request or committing changes, run the test suites with the environment sourced (`source build/lzt_setup.sh`):

```bash
# 1. Fast package unit tests across all domains:
make test

# 2. Full end-to-end reconstruction & EDM validation pipeline (Zee):
make rtest

# 3. Physics Validation — 500 Zee events (matches physval_zee.yml):
make ztest

# 4. Physics Validation — 100 JF17 events (matches physval_jf17.yml):
make jtest

# 5. GeoView visualizer unit tests:
python3 viewers/geoview/tests/test_clean_architecture.py -v
```

See [tests/README.md](tests/README.md) for the complete stage DAG, individual stage commands, and reference management guide.

---

## 📚 Documentation & References

- **📖 [Official Documentation (GitHub Pages)](https://lorenzetti-ufrj-br.github.io/lorenzetti/)**: Full installation, pipeline, lifecycle hooks, testing, and C++/Python API reference (`docs/`).
- **[CHANGE_NOTES.md](CHANGE_NOTES.md)**: Comprehensive architectural guide and detailed changelog.
- **[docs/flags.md](docs/flags.md)**: Complete reference manual for all `@dataclass` configuration flags.
- **[docs/PRODUCTION.md](docs/PRODUCTION.md)**: SLURM production manager (`prod_manager.py`) and Auto-Scout campaigns.
- **[geometry/README.md](geometry/README.md)**: Detailed geometry architecture (`GALTIC`, `ATLAS`).
- **[geometry/GALTIC/README.md](geometry/GALTIC/README.md)**: GALTIC parametric calorimeter design and JSON specifications.
- **[geometry/ATLAS/README.md](geometry/ATLAS/README.md)**: ATLAS Run 4 geometry, GeoModel, and frozen showers.
- **[viewers/README.md](viewers/README.md)**: Web viewers — **GeoView** (`viewers/geoview/`) and **ProdView** (`viewers/prodview/`).
- **[magfield/README.md](magfield/README.md)**: Tabulated magnetic field service and steppers.
- **[tests/README.md](tests/README.md)**: Unit, reconstruction, and physics validation test suite.

---

## 📝 Citation

If you use Lorenzetti in your research, please cite:

> **Lorenzetti Showers: A general-purpose framework for supporting signal reconstruction and triggering with calorimeters**  
> *Computer Physics Communications*, Volume 286, 2023, 108671.  
> DOI: [10.1016/j.cpc.2023.108671](https://doi.org/10.1016/j.cpc.2023.108671)

---

## 📄 License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)**. See the [LICENSE](LICENSE) file for details.
