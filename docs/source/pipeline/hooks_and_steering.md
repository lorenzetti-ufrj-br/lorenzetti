# Lifecycle Hooks & Dynamic Steering

Every CLI transform (`simu_trf.py`, `merge_trf.py`, `digit_trf.py`, `reco_trf.py`, `ntuple_trf.py`, `parquet_trf.py`, `monitoring_trf.py`) supports three lifecycle hooks powered by `GaugiKernel.run_hook`:

- **`--pre-init`**: runs *before* algorithms and detector construction are instantiated (ideal for modifying `JobFlags`).
- **`--pre-exec`**: runs *after* `ComponentAccumulator` (`acc`) is assembled and *before* `acc.run()` (ideal for inspecting or tweaking algorithms).
- **`--post-exec`**: runs *after* `acc.run()` completes (ideal for post-checks or notifications).

Each hook accepts either **inline Python code** or a **path to a `.py` script file**.

## 1. Inline Python Steering

```bash
digit_trf.py -i Zee.HIT.root -o Zee.ESD.root \
  --pre-init "from CaloCellBuilder import CaloFlags; CaloFlags.DoCrossTalk = True; CaloFlags.ElectronicNoise = False"

reco_trf.py -i Zee.ESD.root -o Zee.AOD.root \
  --pre-init "from CaloClusterBuilder import CaloClusterFlags; CaloClusterFlags.EtaWindow = 0.3" \
  --post-exec "print('Finished AOD:', output_file)"
```

## 2. Script File Injection (`.py`)

```bash
simu_trf.py -i Zee.EVT.root -o Zee.HIT.root --detector galtic --version 2 \
  --pre-init my_pre_init.py \
  --pre-exec my_pre_exec.py \
  --post-exec my_post_exec.py
```

Example `my_pre_init.py`:
```python
from CaloHitBuilder import CaloHitFlags
from magfield import MagFieldFlags

MagFieldFlags.Enable = True
CaloHitFlags.DoBirksLaw = True
CaloHitFlags.NeutronTimeCut = 150.0
```

## 3. Flags Reference

```{include} ../../flags.md
```
