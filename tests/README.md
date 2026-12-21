# Lorenzetti Test Suite (`tests/`)

Modular unit testing, end-to-end reconstruction pipeline, and EDM/physics validation framework for Lorenzetti.

## Architecture

Installed via `tests/CMakeLists.txt` as the `lzt_tests` Python module and two first-class CLI commands (`unit_tests.py` and `reco_tests.py`) available on `$PATH` after `source build/lzt_setup.sh`:

```text
tests/
├── CMakeLists.txt
├── README.md
├── python/
│   ├── registry.py          # RunContext, StageSpec, STAGES, @stage decorator, run_cmd
│   ├── validators/          # Focused EDM & physics validators (EVT, HIT, ESD, AOD, NTUPLE/Parquet)
│   └── stages/              # Auto-registered @stage modules (generators, simulation, digitization, reconstruction, persistence)
└── scripts/
    ├── unit_tests.py        # Discovers and runs all package unit tests (events, geometry, kernel, magfield, reconstruction, tools, visualizer)
    └── reco_tests.py        # Modular reconstruction & validation runner (supports --stage all or single stages)
```

## Quick Usage

Run the complete test suite (unit tests + full `GALTIC v2` reconstruction & validation):
```bash
make test
```

Override detector, version, or event count:
```bash
make test DETECTOR=GALTIC VERSION=2 NOV=5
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

# Run multiple stages in sequence
reco_tests.py -s digitization -s verify_esd -s reconstruction -s verify_aod
```

## EDM & Physics Validations

- **`verify_evt_*`**: verifies `n_entries == NOV`, finite kinematics (`et >= 0`, `|phi| <= pi`), and process-specific particles (`|pdg_id| == 11` for `Zee`/`Electron`).
- **`verify_hit` / `verify_merge`**: verifies unique `;1` ROOT cycles in `Metadata/`, expected `Detector` and `Flags`, finite `CaloHit` energies, and pileup energy superposition (`E_merged >= E_signal`).
- **`verify_esd`**: verifies `Metadata/` and 1-to-1 `CaloCell` <-> `CaloDetDescriptor` link integrity (`0 <= descriptor_link < len(descriptors)`).
- **`verify_aod`**: verifies full EDM link chain (`Egamma -> CaloCluster -> CaloCell`, `CaloRings -> CaloCluster`) and shower shape physics bounds (`reta`, `rphi`, `eratio` in `[0, 1.05]`, `weta2 >= 0`).
- **`verify_ntuple_parquet`**: verifies ROOT NTUPLE and Parquet readability.
