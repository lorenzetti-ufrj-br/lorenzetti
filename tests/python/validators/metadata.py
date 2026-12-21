"""ROOT Metadata/ directory validator (unique ;1 cycle, detector, and ConfigFlags)."""

from pathlib import Path
from typing import Any, Dict


def verify_metadata_unique(filepath: Path, expected_detector: str) -> Dict[str, Any]:
    """Ensure Metadata/ exists with unique cycle ;1, expected detector, and populated Flags."""
    import ROOT
    from GaugiKernel.Metadata import read_root_metadata

    assert filepath.is_file() and filepath.stat().st_size > 0, f"Missing or empty file: {filepath}"
    f = ROOT.TFile.Open(str(filepath), "READ")
    assert f and not f.IsZombie(), f"Corrupt ROOT file: {filepath}"
    try:
        mdir = f.GetDirectory("Metadata")
        assert mdir, f"Missing Metadata/ directory in {filepath}"
        keys = [(k.GetName(), k.GetCycle()) for k in mdir.GetListOfKeys()]
        assert keys, f"Empty Metadata/ directory in {filepath}"
        assert all(c == 1 for _, c in keys), f"Duplicate ROOT Metadata cycles in {filepath}: {keys}"
    finally:
        f.Close()

    meta = read_root_metadata(str(filepath))
    det = str(meta.get("Detector", "")).upper()
    assert det == expected_detector.upper(), (
        f"Detector mismatch in {filepath}: expected '{expected_detector}', got '{det}'"
    )
    assert "Flags" in meta and isinstance(meta["Flags"], dict) and len(meta["Flags"]) > 0, (
        f"Missing or empty Flags in Metadata/ConfigJSON of {filepath}"
    )
    return meta
