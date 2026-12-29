# Quick Start (Running Locally)

After building and sourcing the environment (`source build/lzt_setup.sh`), you can run the full simulation-to-Parquet pipeline locally in one command or step by step.

## Option 1: Complete Automated Pipeline

```bash
python3 examples/run_reco_sequence.py
```

## Option 2: Step-by-Step Local Run (`EVT → HIT → ESD → AOD → Parquet`)

```bash
# 1. Generate 100 Z -> ee events
gen_zee.py -o Zee.EVT.root --nov 100

# 2. Geant4 simulation (GALTIC v2, 4 threads, magnetic field enabled by default)
simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector galtic --version 2 -nt 4

# 3. Digitization (auto-detects detector from Metadata/)
digit_trf.py -i Zee.HIT.root -o Zee.ESD.root

# 4. Reconstruction (clusters, shower shapes, Ringer rings, EgammaMonitoring)
reco_trf.py -i Zee.ESD.root -o Zee.AOD.root

# 5. Export to Apache Parquet for ML (PyTorch / Pandas)
parquet_trf.py -i Zee.AOD.root -o Zee.parquet
```

## Option 3: Inspect Geometry & Events in GeoView

```bash
geoview.py -i build/data/GALTIC/galtic_v2_geometry.json -e Zee.HIT.root --port 8050
```

Open `http://127.0.0.1:8050` in your browser to explore 3D WebGL, 2D `R-Z` / `X-Y`, cell granularity grids, HIT/ESD energy deposits, and high-DPI PNG / vector PDF exports.
