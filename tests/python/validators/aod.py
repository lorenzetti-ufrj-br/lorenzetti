"""AOD file validator (Metadata, Egamma/Cluster/Rings/Cell links, and shower shape physics)."""

from pathlib import Path
import math

from lzt_tests.validators.metadata import verify_metadata_unique


def verify_aod_links_and_physics(filepath: Path, expected_nov: int, detector: str) -> None:
    """Validate AOD Metadata, full EDM link chain, and CaloCluster/CaloRings physics bounds."""
    import ROOT

    verify_metadata_unique(filepath, detector)
    f = ROOT.TFile.Open(str(filepath), "READ")
    assert f and not f.IsZombie(), f"Corrupt AOD file: {filepath}"
    try:
        tree = f.Get("CollectionTree")
        assert tree is not None, f"Missing CollectionTree in {filepath}"
        assert tree.GetEntries() == expected_nov, (
            f"Expected {expected_nov} events in {filepath}, got {tree.GetEntries()}"
        )
        for i in range(tree.GetEntries()):
            tree.GetEntry(i)
            cells = list(getattr(tree, "CaloCellContainer_Cells", []))
            clusters = list(getattr(tree, "CaloClusterContainer_Clusters", []))
            rings = list(getattr(tree, "CaloRingsContainer_Rings", []))
            electrons = list(getattr(tree, "ElectronContainer_Electrons", []))

            if clusters:
                if rings:
                    assert len(rings) == len(clusters), (
                        f"Event {i}: {len(rings)} CaloRings != {len(clusters)} CaloClusters"
                    )
                if electrons:
                    assert len(electrons) == len(clusters), (
                        f"Event {i}: {len(electrons)} Electrons != {len(clusters)} CaloClusters"
                    )

            cell_hashes = {getattr(c, "descriptor_link", idx) for idx, c in enumerate(cells)}
            for cl in clusters:
                assert math.isfinite(cl.e) and math.isfinite(cl.et) and cl.et >= 0.0
                for var in ("reta", "rphi", "eratio"):
                    val = float(getattr(cl, var, 0.0))
                    assert math.isfinite(val) and -0.05 <= val <= 1.05, (
                        f"Event {i}: out-of-bounds cluster {var}={val}"
                    )
                weta2 = float(getattr(cl, "weta2", 0.0))
                assert math.isfinite(weta2) and weta2 >= 0.0, f"Event {i}: invalid weta2={weta2}"
                if cells:
                    for link in getattr(cl, "cell_links", []):
                        assert link in cell_hashes or (0 <= link < len(cells)), (
                            f"Event {i}: invalid cluster cell_link={link}"
                        )

            for r in rings:
                if clusters:
                    link = getattr(r, "cluster_index", getattr(r, "cluster_link", 0))
                    assert 0 <= link < len(clusters), f"Event {i}: invalid ring cluster_index={link}"
                rvals = list(getattr(r, "rings", []))
                assert all(math.isfinite(v) for v in rvals), f"Event {i}: NaN/Inf in CaloRings"

            for el in electrons:
                if clusters:
                    link = getattr(el, "cluster_index", getattr(el, "cluster_link", 0))
                    assert 0 <= link < len(clusters), f"Event {i}: invalid electron cluster_index={link}"
    finally:
        f.Close()
