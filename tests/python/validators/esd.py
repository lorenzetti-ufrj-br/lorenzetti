"""ESD file validator (Metadata + CaloCell <-> CaloDetDescriptor link integrity)."""

from pathlib import Path
import math

from lzt_tests.validators.metadata import verify_metadata_unique


def _resolve_root_files(path: Path) -> list[Path]:
    if path.is_dir():
        files = sorted(path.glob("*.root"))
        assert files, f"No .root files found in directory: {path}"
        return files
    return [path]


def verify_esd_links(filepath: Path, expected_nov: int, detector: str) -> None:
    """Validate ESD Metadata, entry count, and 1-to-1 CaloCell <-> CaloDetDescriptor links."""
    import ROOT

    files = _resolve_root_files(filepath)
    total_entries = 0
    for fp in files:
        verify_metadata_unique(fp, detector)
        f = ROOT.TFile.Open(str(fp), "READ")
        assert f and not f.IsZombie(), f"Corrupt ESD file: {fp}"
        try:
            tree = f.Get("CollectionTree")
            assert tree is not None, f"Missing CollectionTree in {fp}"
            n_entries = tree.GetEntries()
            total_entries += n_entries
            for i in range(n_entries):
                tree.GetEntry(i)
                cells = list(getattr(tree, "CaloCellContainer_Cells", []))
                descs = list(
                    getattr(
                        tree,
                        "CaloDetDescriptorContainer_CaloDetDescriptors",
                        getattr(tree, "CaloDetDescriptorContainer_Cells", []),
                    )
                )
                if cells or descs:
                    assert len(cells) == len(descs), (
                        f"Event {i} in {fp}: {len(cells)} CaloCells != {len(descs)} CaloDetDescriptors"
                    )
                    desc_hashes = {getattr(d, "hash", idx) for idx, d in enumerate(descs)}
                    for c in cells:
                        assert math.isfinite(c.e) and math.isfinite(c.et), (
                            f"Non-finite cell energy in {fp} event {i}"
                        )
                        link = getattr(c, "descriptor_link", 0)
                        assert link in desc_hashes or (0 <= link < len(descs)), (
                            f"Broken descriptor_link={link} (n_desc={len(descs)}) in {fp} event {i}"
                        )
        finally:
            f.Close()

    assert total_entries == expected_nov, (
        f"Expected {expected_nov} events in {filepath}, got {total_entries}"
    )
