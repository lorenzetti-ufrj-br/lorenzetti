# Lorenzetti Test Suite (`tests/`)

This directory organizes the Lorenzetti automated test suite into two standalone packages:

- **[`tests/test_units/`](test_units/README.md)**: Fast unit tests and a unified discovery runner (`scripts/run_unit_tests.py`) covering all package-level unit tests across the repository.
- **[`tests/test_reco/`](test_reco/README.md)**: End-to-end physics reconstruction sequences (`EVT → HIT → ESD → AOD → NTUPLE / Parquet`), pileup overlay, and monitoring validation with shared session artifact reuse, individual PDF figures, and a 16:9 PDF slide deck (`python/report.py`).

---

## Quick Start

Inside the Lorenzetti container (after `make` and `source build/lzt_setup.sh`):

```bash
# Run all unit tests across all packages
make test-units

# Run end-to-end reconstruction sequence tests (defaults: DETECTOR=galtic, VERSION=2, NOV=5)
make test-reco

# Custom detector, integer version, and event count
make test-reco DETECTOR=atlas VERSION=2 NOV=2

# Run everything
make test
```
