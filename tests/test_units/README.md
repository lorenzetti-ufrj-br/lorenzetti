# Lorenzetti Unit Tests (`tests/test_units/`)

Unified unit test package discovering and executing fast package-level unit tests across the Lorenzetti repository.

---

## Architecture

```mermaid
graph TD
    subgraph Entry ["CLI & Make Entry"]
        Make["tests/test_units/Makefile"] --> CLI["scripts/run_unit_tests.py (Typer)"]
    end

    subgraph Discovery ["Discovery Engine (python/__init__.py)"]
        CLI --> Discover["discover_and_run()"]
        Discover --> Kernel["kernel/GaugiKernel &amp; GeoKernel"]
        Discover --> Events["events/*/tests (8 EDM packages)"]
        Discover --> Geo["geometry/GALTIC &amp; ATLAS + magfield"]
        Discover --> Reco["reconstruction &amp; tools/calorimeter"]
        Discover --> Vis["visualizer/tests + test_parallel.py"]
    end
```

---

## Usage

```bash
# Run all unit tests (from repo root)
make test-units

# Or from tests/test_units/
make all

# Run only a specific package (substring match)
python3 tests/test_units/scripts/run_unit_tests.py --package CaloCell
```
