"""HIT and HIT_Merged file validator (Metadata, entry count, CaloHits integrity)."""

from pathlib import Path
import math

from lzt_tests.validators.metadata import verify_metadata_unique


def _iter_floats(obj):
    if isinstance(obj, (int, float)):
        yield float(obj)
    elif hasattr(obj, "__iter__") and not isinstance(obj, (str, bytes)):
        for item in obj:
            yield from _iter_floats(item)


def _resolve_root_files(path: Path) -> list[Path]:
    if path.is_dir():
        files = sorted(path.glob("*.root"))
        assert files, f"No .root files found in directory: {path}"
        return files
    return [path]


def verify_hit_file(filepath: Path, expected_nov: int, detector: str) -> float:
    """Validate HIT Metadata, entry count, and CaloHit energy finiteness; returns total energy."""
    import ROOT

    files = _resolve_root_files(filepath)
    total_energy = 0.0
    total_entries = 0
    for fp in files:
        verify_metadata_unique(fp, detector)
        f = ROOT.TFile.Open(str(fp), "READ")
        assert f and not f.IsZombie(), f"Corrupt HIT file: {fp}"
        try:
            tree = f.Get("CollectionTree")
            assert tree is not None, f"Missing CollectionTree in {fp}"
            n_entries = tree.GetEntries()
            total_entries += n_entries
            for i in range(n_entries):
                tree.GetEntry(i)
                hits = getattr(tree, "CaloHitContainer_Hits", None)
                if hits is not None:
                    for h in hits:
                        edep = getattr(h, "edep", getattr(h, "e", 0.0))
                        for e in _iter_floats(edep):
                            assert math.isfinite(e), f"Non-finite hit energy in {fp} event {i}"
                            total_energy += max(0.0, e)
        finally:
            f.Close()
    assert total_entries == expected_nov, (
        f"Expected {expected_nov} events in {filepath}, got {total_entries}"
    )
    return total_energy


def verify_merge_file(merged_path: Path, signal_path: Path, expected_nov: int, detector: str) -> None:
    """Validate merged HIT file integrity and verify pileup energy superposition."""
    e_sig = verify_hit_file(signal_path, expected_nov=expected_nov, detector=detector)
    e_mrg = verify_hit_file(merged_path, expected_nov=expected_nov, detector=detector)
    assert e_mrg >= e_sig - 1e-6, (
        f"Merged HIT total energy ({e_mrg:.2f}) is lower than pure signal ({e_sig:.2f})"
    )
