# Testing & Physics Validation

Before committing or opening a Pull Request, run the test suites with the environment sourced (`source build/lzt_setup.sh`):

## Quick Makefile Targets

```bash
# 1. Fast unit test suites across all packages (32 suites)
make test

# 2. Full end-to-end reconstruction & EDM link validation (Zee)
make rtest

# 3. Physics Validation — 500 Zee events (ROOT EgammaMonitoring TH1F + PDF report)
make ztest

# 4. Physics Validation — 500 JF17 events (ROOT EgammaMonitoring TH1F + PDF report)
make jtest

# 5. GeoView visualizer unit tests
python3 visualizer/tests/test_clean_architecture.py -v
```

## Updating PhysVal References

When an intentional geometry or physics change alters shower shapes, regenerate the versioned JSON reference with `--update-ref`:

```bash
reco_tests.py \
  -s generation -s simulation -s digitization -s reconstruction -s physval \
  --sample zee --detector GALTIC --version 2 --nov 500 --seed 512 \
  --output-dir build/physval_zee --update-ref

reco_tests.py \
  -s generation -s simulation -s digitization -s reconstruction -s physval \
  --sample jf17 --detector GALTIC --version 2 --nov 500 --seed 512 \
  --output-dir build/physval_jf17 --update-ref
```

## Full Test Suite Documentation

```{include} ../../../tests/README.md
```
