"""ESD file validator (Metadata + CaloCell <-> CaloDetDescriptor link integrity)."""

from pathlib import Path
import math

from lzt_tests.validators.metadata import verify_metadata_unique


def verify_esd_links(filepath: Path, expected_nov: int, detector: str) -> None:
    """Validate ESD Metadata, entry count, and 1-to-1 CaloCell <-> CaloDetDescriptor links."""
    import ROOT

    verify_metadata_unique(filepath, detector)
    f = ROOT.TFile.Open(str(filepath), "READ")
    assert f and not f.IsZombie(), f"Corrupt ESD file: {filepath}"
    try:
        tree = f.Get("CollectionTree")
        assert tree is not None, f"Missing CollectionTree in {filepath}"
        assert tree.GetEntries() == expected_nov, (
            f"Expected {expected_nov} events in {filepath}, got {tree.GetEntries()}"
        )
        for i in range(tree.GetEntries()):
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
                    f"Event {i} in {filepath}: {len(cells)} CaloCells != {len(descs)} CaloDetDescriptors"
                )
                desc_hashes = {getattr(d, "hash", idx) for idx, d in enumerate(descs)}
                for c in cells:
                    assert math.isfinite(c.e) and math.isfinite(c.et), (
                        f"Non-finite cell energy in {filepath} event {i}"
                    )
                    link = getattr(c, "descriptor_link", 0)
                    assert link in desc_hashes or (0 <= link < len(descs)), (
                        f"Broken descriptor_link={link} (n_desc={len(descs)}) in {filepath} event {i}"
                    )
    finally:
        f.Close()
