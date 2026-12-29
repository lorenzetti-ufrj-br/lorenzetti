# Contributing & Git Workflow

## 1. Branch & Commit Workflow

```bash
# 1. Create a feature branch from the active development branch
git checkout -b feat/my-feature

# 2. Build and run local tests before committing
make
source build/lzt_setup.sh
make test
make rtest

# 3. Stage, commit, and push
git status
git add <files>
git commit -m "feat: concise description of change"
git push -u origin feat/my-feature
```

## 2. Coding & Naming Conventions

- **Data assets:** lightweight configuration/geometry/pulse files (`< 2 MB`) are versioned locally in `snake_case` (e.g. `pulse_lar.dat`, `galtic_v2_geometry.json`). Heavy binaries (`> 10 MB`) use `gaugi_download`.
- **CLI scripts:** use `typer` + `GaugiKernel.run_hook` for `--pre-init`, `--pre-exec`, and `--post-exec`.
- **Documentation:** update package `README.md` files directly — the Sphinx `docs/` site automatically includes them.

## 3. GitHub Actions CI Checks

Every `push` and `pull_request` triggers four automated workflows:

| Workflow | File | Scope |
|---|---|---|
| **CI Tests** | `.github/workflows/ci.yml` | Builds the framework and runs all 32 unit test suites (`unit_tests.py`). |
| **Reco Sequence** | `.github/workflows/reco_sequence.yml` | Full DAG (`EVT → HIT → merge → ESD → AOD → NTUPLE/Parquet`) + EDM audits. |
| **PhysVal Zee** | `.github/workflows/physval_zee.yml` | 500 `Zee` events vs `galtic_v2_zee_ref.json` + PDF report & PR comment. |
| **PhysVal JF17** | `.github/workflows/physval_jf17.yml` | 500 `JF17` events vs `galtic_v2_jf17_ref.json` + PDF report & PR comment. |
