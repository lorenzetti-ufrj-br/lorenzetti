"""EVT file kinematic and process-specific validator."""

from pathlib import Path
import math


def _resolve_root_files(path: Path) -> list[Path]:
    if path.is_dir():
        files = sorted(path.glob("*.root"))
        assert files, f"No .root files found in directory: {path}"
        return files
    assert path.is_file() and path.stat().st_size > 0, f"Missing or empty EVT file: {path}"
    return [path]


def verify_evt(filepath: Path, expected_nov: int, process: str = "zee") -> None:
    """Validate EVT entry count, finite kinematics, and process-specific particle content."""
    import ROOT

    files = _resolve_root_files(filepath)
    total_entries = 0
    for fp in files:
        f = ROOT.TFile.Open(str(fp), "READ")
        assert f and not f.IsZombie(), f"Corrupt EVT file: {fp}"
        try:
            tree = f.Get("particles") or f.Get("CollectionTree")
            assert tree is not None, f"No particles/CollectionTree found in {fp}"
            n_entries = tree.GetEntries()
            total_entries += n_entries
            for evt_idx in range(n_entries):
                tree.GetEntry(evt_idx)
                pdg_ids = list(getattr(tree, "p_pdg_id", []))
                ets = list(getattr(tree, "p_et", []))
                etas = list(getattr(tree, "p_eta", []))
                phis = list(getattr(tree, "p_phi", []))

                for et, eta, phi in zip(ets, etas, phis):
                    assert all(math.isfinite(x) for x in (et, eta, phi)), (
                        f"Non-finite kinematics in {fp} event {evt_idx}"
                    )
                    assert (et >= 0.0 or math.isclose(et, -1.0)) and abs(phi) <= 2.0 * math.pi + 1e-3, (
                        f"Out-of-range kinematics in {fp} event {evt_idx}: et={et}, phi={phi}"
                    )

                if process in ("zee", "single", "overlapped_zee") and pdg_ids:
                    n_elec = sum(1 for p in pdg_ids if abs(int(p)) == 11)
                    assert n_elec >= 1, f"Event {evt_idx} in {fp} has no electrons (|pdg|==11)"
        finally:
            f.Close()

    assert total_entries == expected_nov, (
        f"Expected {expected_nov} events in {filepath}, got {total_entries}"
    )
