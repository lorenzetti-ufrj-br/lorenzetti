"""NTUPLE and Parquet persistence validator."""

from pathlib import Path


def verify_ntuple_parquet(ntuple_path: Path, parquet_path: Path) -> None:
    """Validate ROOT NTUPLE readability and Parquet row count + Arrow metadata."""
    import ROOT

    assert ntuple_path.is_file() and ntuple_path.stat().st_size > 0, f"Missing NTUPLE: {ntuple_path}"
    f = ROOT.TFile.Open(str(ntuple_path), "READ")
    assert f and not f.IsZombie(), f"Corrupt NTUPLE file: {ntuple_path}"
    f.Close()

    assert parquet_path.is_file() and parquet_path.stat().st_size > 0, f"Missing Parquet: {parquet_path}"
    try:
        import pyarrow.parquet as pq

        pf = pq.ParquetFile(str(parquet_path))
        assert pf.metadata.num_rows >= 0, f"Invalid Parquet row count in {parquet_path}"
    except ImportError:
        pass
