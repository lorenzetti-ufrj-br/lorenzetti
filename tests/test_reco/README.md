# Lorenzetti Reconstruction Sequence Tests (`tests/test_reco/`)

End-to-end reconstruction sequence test package with shared session artifact reuse, configurable detector/version/event count, and automated PDF figure + 16:9 PDF slide deck generation for monitoring histograms.

---

## Architecture & Shared Session Pipeline

```mermaid
graph TD
    CLI["scripts/run_reco_tests.py<br/>(--detector, --version, --nov)"] --> Session["Shared Session Dir<br/>(evt / hit / esd / aod / ntuple / parquet / monitoring)"]

    Session --> Gen["1. test_generators.py<br/>(Zee.EVT, mb.EVT, JF17, Electron, Overlapped)"]
    Gen --> Reco["2. test_reco_sequence.py<br/>(Reuses Zee.EVT &rarr; HIT &rarr; ESD &rarr; AOD + 2sigma &rarr; NTUPLE + Parquet)"]
    Reco --> Pileup["3. test_pileup_merge_sequence.py<br/>(Reuses mb.EVT &amp; Zee.HIT &rarr; mb.HIT &rarr; merge &rarr; ESD &rarr; AOD)"]
    Reco --> Mon["4. test_monitoring_sequence.py<br/>(Reuses Zee.AOD &rarr; monitoring_trf &rarr; report.py)"]
    Mon --> Deck["monitoring_deck.pdf (16:9)<br/>+ monitoring_pdfs/*.pdf"]
```

---

## Usage

```bash
# Default (detector=galtic, version=2, nov=5)
make all

# Custom detector, integer version, and number of events
make all DETECTOR=atlas VERSION=2 NOV=2 OUTPUT_DIR=./test_artifacts

# Run a single stage
make monitoring DETECTOR=galtic VERSION=2 NOV=5

# Standalone monitoring PDF slide deck CLI
python3 scripts/make_monitoring_deck.py \
  -i expert_monitoring.root \
  --deck monitoring_deck.pdf \
  --figures-dir monitoring_pdfs \
  -r expert_monitoring_ref.root
```
