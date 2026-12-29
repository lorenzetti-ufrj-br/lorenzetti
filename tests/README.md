# Lorenzetti Test Suite (`tests/`)

Modular unit testing, end-to-end reconstruction pipeline, and EDM/physics validation framework for Lorenzetti.

---

## Pipeline & Validation Flow (DAG)

The diagram below shows the exact dependency graph executed both locally (`make test` / `reco_tests.py --stage all`) and in CI/CD (`.github/workflows/reco_sequence.yml`):

```mermaid
flowchart TD
    B["build (make build_sources)"]

    %% Main Zee Reconstruction Chain
    B --> GZ["generation<br/>(Zee.EVT.root)"]
    GZ --> VZ["verify_evt_zee<br/>(kinematics & electrons)"]
    VZ --> SIM["simulation<br/>(Zee.HIT.root, GALTIC v2)"]
    SIM --> VH["verify_hit<br/>(Metadata ;1 & CaloHits)"]

    VH --> DIG["digitization<br/>(Zee.ESD.root, Metadata auto-detect)"]
    DIG --> VE["verify_esd<br/>(CaloCell <-> Descriptor links)"]
    VE --> REC["reconstruction<br/>(Zee.AOD.root)"]
    REC --> VA["verify_aod<br/>(Egamma/Cluster/Rings links & shower shapes)"]

    VA --> NT["ntuple<br/>(Zee.NTUPLE.root)"]
    VA --> PQ["parquet<br/>(Zee.parquet)"]
    VA --> PV["physval<br/>(PhysVal vs Reference + PDF)"]
    VA --> CO["count_objects<br/>(EDM Container & Link Audit)"]
    NT --> VNP["verify_ntuple_parquet<br/>(ROOT + Arrow readability)"]
    PQ --> VNP

    %% Pileup Merge Branch
    B --> GMB["gen_minbias<br/>(mb.EVT.root)"]
    GMB --> VMB["verify_evt_minbias<br/>(kinematics)"]
    SIM --> MRG["merge<br/>(Zee.merged.HIT.root)"]
    VMB --> MRG
    MRG --> VMRG["verify_merge<br/>(Metadata ;1 & E_merged >= E_signal)"]

    %% Standalone Generator Checks
    B --> GJ["gen_jets<br/>(JF17.EVT.root)"] --> VGJ["verify_evt_jets"]
    B --> GS["gen_single<br/>(Electron.EVT.root)"] --> VGS["verify_evt_single"]
    B --> GOZ["gen_overlapped_zee<br/>(OverlappedZee.EVT.root)"] --> VGOZ["verify_evt_overlapped_zee"]
```

---

## Package Architecture

Installed via `tests/CMakeLists.txt` as the `lzt_tests` Python module and two first-class CLI commands (`unit_tests.py` and `reco_tests.py`) available on `$PATH` after `source build/lzt_setup.sh`:

```text
tests/
├── CMakeLists.txt
├── README.md
├── references/              # Versioned PhysVal JSON references (e.g. galtic_v2_zee_ref.json)
├── python/
│   ├── registry.py          # RunContext, StageSpec, STAGES, @stage decorator, live-streaming run_cmd (-v)
│   ├── validators/          # Focused EDM & physics validators (metadata, evt, hit, esd, aod, persistence, physval, counts)
│   └── stages/              # Auto-registered @stage modules (generators, simulation, digitization, reconstruction, persistence)
└── scripts/
    ├── unit_tests.py        # Discovers and runs all package unit tests across 7 domains
    └── reco_tests.py        # Modular reconstruction & validation runner (--stage all or single stages)
```

---

## Stage Catalog & Objectives

| Stage | Dependencies | Objective |
|---|---|---|
| `generation` | — | Generate `Zee.EVT.root` signal events with Pythia8. |
| `verify_evt_zee` | `generation` | Verify `n_entries == NOV`, finite kinematics, and electron presence (`\|pdg\| == 11`). |
| `gen_minbias` | — | Generate `mb.EVT.root` minimum-bias pileup events. |
| `verify_evt_minbias` | `gen_minbias` | Verify `mb.EVT.root` entry count and finite kinematics. |
| `simulation` | `verify_evt_zee` | Run Geant4 simulation (`simu_trf.py`) with `--detector GALTIC --version 2`. |
| `verify_hit` | `simulation` | Verify `Metadata/` unique `;1` cycles, `Detector`, `Flags`, and finite `CaloHit` energies. |
| `merge` | `simulation`, `verify_evt_minbias` | Simulate MinBias hits and overlay pileup (`merge_trf.py --pileup-files`). |
| `verify_merge` | `merge` | Verify merged `Metadata/` deduplication and `E_total(merged) >= E_total(signal)`. |
| `digitization` | `verify_hit` | Run `digit_trf.py` without `--detector` (verifies automatic `Metadata/` detection). |
| `verify_esd` | `digitization` | Verify 1-to-1 `CaloCell <-> CaloDetDescriptor` link integrity and finite cell energies. |
| `reconstruction` | `verify_esd` | Run `reco_trf.py` to build `CaloCluster`, `CaloRings`, and `Electron` (`Egamma`). |
| `verify_aod` | `reconstruction` | Verify full EDM link chain (`Egamma -> Cluster -> Cell`, `Rings -> Cluster`) and shower shape bounds (`reta`, `rphi`, `eratio`, `weta2`). |
| `physval` | `verify_aod` | Compare AOD shower shape distributions (`et`, `reta`, `rphi`, `rhad`, `eratio`, `weta2`, `f1`, `f3`) against `tests/references/` (`Δ(σ)` + `KS`) and always generate `physval_report.pdf`. |
| `ntuple` | `verify_aod` | Export `Zee.AOD.root` to flat ROOT `Zee.NTUPLE.root`. |
| `parquet` | `verify_aod` | Export `Zee.AOD.root` to columnar `Zee.parquet`. |
| `verify_ntuple_parquet` | `ntuple`, `parquet` | Verify both `Zee.NTUPLE.root` and `Zee.parquet` are non-empty and readable. |
| `count_objects` | `verify_aod` | Dynamically audit all `CollectionTree` containers across `HIT`, `ESD`, and `AOD` (object counts, min/max/mean per event, and zero broken EDM links) and emit `object_counts.md`. |
| `gen_jets` / `verify_evt_jets` | — | Standalone JF17 dijet generator and kinematics check. |
| `gen_single` / `verify_evt_single` | — | Standalone single-electron particle-gun generator and kinematics check. |
| `gen_overlapped_zee` / `verify_evt_overlapped_zee` | — | Standalone overlapped `Zee` generator and kinematics check. |

---

## Quick Usage

Run the complete test suite (all unit tests + full `GALTIC v2` reconstruction & validation):
```bash
make test
```

Override detector, version, or event count (default: `GALTIC v2`, `20` events):
```bash
make test DETECTOR=GALTIC VERSION=2 NOV=20
```

### Running Unit Tests (`unit_tests.py`)

```bash
# Run all 32 package unit test suites with real-time progress
unit_tests.py

# Export a Markdown summary (used by GitHub Actions Job Summary & PR comments)
unit_tests.py --markdown build/unit_summary.md
```

### Running Individual Stages (`reco_tests.py`)

```bash
# List all registered stages and dependencies
reco_tests.py --list-stages

# Run a single stage (used by each node in .github/workflows/reco_sequence.yml)
reco_tests.py --stage generation     --output-dir build/reco_tests_out
reco_tests.py --stage verify_evt_zee --output-dir build/reco_tests_out
reco_tests.py --stage simulation     --output-dir build/reco_tests_out --detector GALTIC --version 2 --threads 5
reco_tests.py --stage verify_hit     --output-dir build/reco_tests_out
reco_tests.py --stage count_objects  --output-dir build/reco_tests_out

# Run multiple stages in sequence
reco_tests.py -s digitization -s verify_esd -s reconstruction -s verify_aod -s count_objects
```

### Physics Validation (`physval`), Reference Management & CI PR Reports

`physval` compares reconstructed AOD shower shapes against a lightweight versioned reference in `tests/references/<detector>_v<version>_zee_ref.json` using fixed random seeds (`--seed 512`) and **always** generates a publication-quality PDF (`<out_dir>/physval_report.pdf`, black unfilled line for Reference, blue unfilled line for New, plus `New/Ref` ratio plots) and Markdown summary (`<out_dir>/physval_summary.md`):

```bash
# Run physics validation against the current reference
reco_tests.py --stage physval --detector GALTIC --version 2

# Interactively review the diff table + PDF and optionally update the reference
reco_tests.py --stage physval --detector GALTIC --version 2 --review

# Non-interactively overwrite the reference JSON after an intentional physics change
reco_tests.py --stage physval --detector GALTIC --version 2 --update-ref

# End-to-end PhysVal pipelines (500 events, seed=512, matching physval_zee.yml & physval_jf17.yml)
# Shortcuts via Makefile: `make ztest` (Zee) and `make jtest` (JF17)
reco_tests.py \
  -s generation -s simulation -s digitization -s reconstruction -s physval \
  --sample zee --detector GALTIC --version 2 --nov 500 --seed 512 \
  --output-dir build/physval_zee --update-ref

reco_tests.py \
  -s generation -s simulation -s digitization -s reconstruction -s physval \
  --sample jf17 --detector GALTIC --version 2 --nov 500 --seed 512 \
  --output-dir build/physval_jf17 --update-ref
```

In GitHub Actions (`.github/workflows/ci.yml`), `unit_summary.md`, `physval_summary.md`, and `object_counts.md` are automatically published to the **Job Summary** and posted as a single auto-updating comment on Pull Requests alongside the downloadable `physval-report` PDF artifact.
