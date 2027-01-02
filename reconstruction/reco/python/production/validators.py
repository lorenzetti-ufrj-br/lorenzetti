"""Fast per-stage output validators for ROOT and Parquet tiers."""

from pathlib import Path
from typing import Dict, Optional, Tuple

STAGE_VALIDATION_SPEC: Dict[str, Tuple[str, Optional[str]]] = {
    "gen":        ("root_tree", "particles"),
    "simu":       ("root_tree", "CollectionTree"),
    "merge":      ("root_tree", "CollectionTree"),
    "digit":      ("root_tree", "CollectionTree"),
    "reco":       ("root_tree", "CollectionTree"),
    "ntuple":     ("root_tree", "physics"),
    "parquet":    ("parquet",   None),
    "monitoring": ("root_dir",  "EgammaMonitoring"),
}


def validate_stage_output(
    stage_name: str,
    path: Path,
    min_entries: int = 1,
) -> Tuple[bool, str]:
    """Validate a stage output file and return (is_valid, reason)."""
    if stage_name not in STAGE_VALIDATION_SPEC:
        return False, f"unknown_stage:{stage_name}"
    if not path.exists():
        return False, "missing"
    if path.stat().st_size == 0:
        return False, "empty_file (0 bytes)"

    kind, target = STAGE_VALIDATION_SPEC[stage_name]

    if kind == "parquet":
        try:
            import pyarrow.parquet as pq
            pf = pq.ParquetFile(path)
            rows = int(pf.metadata.num_rows)
            if rows < min_entries:
                return False, f"parquet_rows={rows} < {min_entries}"
            return True, f"ok (rows={rows})"
        except Exception as exc:
            return False, f"parquet_corrupt: {exc}"

    try:
        import ROOT
        ROOT.gErrorIgnoreLevel = ROOT.kFatal
        tfile = ROOT.TFile.Open(str(path), "READ")
        if not tfile or tfile.IsZombie():
            return False, "root_zombie"
        if tfile.TestBit(ROOT.TFile.kRecovered):
            tfile.Close()
            return False, "root_unclosed_recovered"

        if kind == "root_tree":
            tree = tfile.Get(target)
            if not tree:
                tfile.Close()
                return False, f"missing_tree:{target}"
            entries = int(tree.GetEntries())
            tfile.Close()
            if entries < min_entries:
                return False, f"tree_entries={entries} < {min_entries}"
            return True, f"ok (entries={entries})"

        if kind == "root_dir":
            tdir = tfile.Get(target)
            ok = bool(tdir)
            tfile.Close()
            return (True, "ok") if ok else (False, f"missing_dir:{target}")

        tfile.Close()
        return False, f"unsupported_kind:{kind}"
    except Exception as exc:
        return False, f"root_error: {exc}"
