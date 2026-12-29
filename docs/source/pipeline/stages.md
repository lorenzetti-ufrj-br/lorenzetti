# Pipeline Stages (`EVT → HIT → ESD → AOD → NTUPLE / Parquet`)

Lorenzetti models the full HEP calorimeter dataflow using declarative Typer CLI transforms (`*_trf.py`). All transforms support multiprocessing (`-nw`), multithreading (`-nt`), and lifecycle hooks (`--pre-init`, `--pre-exec`, `--post-exec`).

## 1. Event Generation (`EVT`)
Generates primary physics events with Pythia8 and kinematic filters:
```bash
gen_zee.py -o Zee.EVT.root --nov 100
gen_jets.py -o JF17.EVT.root --nov 100 --eta-min 0.0 --eta-max 1.4
gen_minbias.py -o MinBias.EVT.root --nov 1000
gen_single.py -p Electron --eta-min 0 --eta-max 1.8 --nov 100 -o Electron.EVT.root
```

## 2. Geant4 Simulation (`simu_trf.py` — `EVT → HIT`)
Simulates particle showers in `GALTIC` (v1/v2) or `ATLAS` geometry. The solenoid magnetic field is enabled by default (`--disable-magnetic-field` to turn off).
```bash
simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector galtic --version 2 -nt 4
simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector atlas -nt 4
```

## 3. Pileup Overlay (`merge_trf.py` — `HIT → HIT_Merged`)
Overlays simulated minimum-bias pileup hits onto signal hits:
```bash
merge_trf.py -i Zee.HIT.root --pileup-files MinBias.HIT.root -o Zee.HIT_Merged.root --pileup-avg 60
```

## 4. Digitization (`digit_trf.py` — `HIT → ESD`)
Applies electronic pulse shaping (`pulse_lar.dat`, `pulse_tile.dat`), noise, optional cross-talk, and Optimal Filtering. Automatically detects detector geometry from ROOT `Metadata/`.
```bash
digit_trf.py -i Zee.HIT.root -o Zee.ESD.root
```

## 5. Reconstruction & Monitoring (`reco_trf.py` — `ESD → AOD`)
Builds `CaloCluster`, `CaloRings` (6 ring models), `xAOD::Electron`, and `EgammaMonitoring` ROOT `TH1F` histograms (enabled by default; pass `--no-monitoring` to disable):
```bash
reco_trf.py -i Zee.ESD.root -o Zee.AOD.root
```

## 6. Ntuple & Parquet Export (`ntuple_trf.py` / `parquet_trf.py`)
Flattens AOD containers into a ROOT `physics` TTree or columnar Apache Parquet:
```bash
ntuple_trf.py -i Zee.AOD.root -o Zee.NTUPLE.root
parquet_trf.py -i Zee.AOD.root -o Zee.parquet
```

## 7. Standalone Monitoring (`monitoring_trf.py`)
Extracts `expert_monitoring.root` histograms from existing AOD files:
```bash
monitoring_trf.py -i Zee.AOD.root -o expert_monitoring.root
```
