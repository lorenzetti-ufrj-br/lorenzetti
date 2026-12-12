"""
Metadata.py - Persistent LorenzettiMetadata storage inside ROOT (Metadata/ TDirectory)
and Parquet (Arrow schema.metadata) files.
"""

from datetime import datetime
from typing import Any, Dict, Optional
import json
import os

__all__ = [
    "METADATA_DIR",
    "write_root_metadata",
    "read_root_metadata",
    "write_parquet_metadata",
    "read_parquet_metadata",
    "propagate_metadata",
]

METADATA_DIR = "Metadata"


def write_root_metadata(filepath: str, metadata: Dict[str, Any]) -> None:
    """Writes a structured Metadata/ TDirectory directly inside an existing ROOT file."""
    if not filepath or not os.path.isfile(filepath):
        return
    import ROOT

    f = ROOT.TFile.Open(filepath, "UPDATE")
    if not f or f.IsZombie():
        return
    try:
        mdir = f.GetDirectory(METADATA_DIR) or f.mkdir(METADATA_DIR)
        mdir.cd()
        for key in ("Detector", "Version", "GeometryFile", "MagneticField"):
            if key in metadata and metadata[key] is not None:
                ROOT.TNamed(key, str(metadata[key])).Write(key, ROOT.TObject.kOverwrite)
        ROOT.TNamed("ConfigJSON", json.dumps(metadata, indent=2)).Write(
            "ConfigJSON", ROOT.TObject.kOverwrite
        )
    finally:
        f.Close()


def read_root_metadata(filepath: str) -> Dict[str, Any]:
    """Reads Metadata/ConfigJSON from inside a ROOT file (returns {} if absent)."""
    if not filepath or not os.path.isfile(filepath):
        return {}
    import ROOT

    f = ROOT.TFile.Open(filepath, "READ")
    if not f or f.IsZombie():
        return {}
    try:
        mdir = f.GetDirectory(METADATA_DIR)
        if not mdir:
            return {}
        obj = mdir.Get("ConfigJSON")
        if obj and hasattr(obj, "GetTitle"):
            return json.loads(obj.GetTitle())
        return {}
    finally:
        f.Close()


def write_parquet_metadata(filepath: str, metadata: Dict[str, Any]) -> None:
    """Writes LorenzettiMetadata JSON into the Arrow schema.metadata of a Parquet file."""
    if not filepath or not os.path.isfile(filepath):
        return
    try:
        import pyarrow.parquet as pq
    except ImportError:
        return
    table = pq.read_table(filepath)
    existing = dict(table.schema.metadata or {})
    existing[b"lorenzetti_metadata"] = json.dumps(metadata).encode("utf-8")
    pq.write_table(table.replace_schema_metadata(existing), filepath)


def read_parquet_metadata(filepath: str) -> Dict[str, Any]:
    """Reads LorenzettiMetadata JSON from a Parquet file's Arrow schema.metadata."""
    if not filepath or not os.path.isfile(filepath):
        return {}
    try:
        import pyarrow.parquet as pq
    except ImportError:
        return {}
    schema = pq.read_schema(filepath)
    raw = (schema.metadata or {}).get(b"lorenzetti_metadata")
    return json.loads(raw.decode("utf-8")) if raw else {}


def propagate_metadata(
    input_file: str,
    output_file: str,
    step: str,
    extra: Optional[Dict[str, Any]] = None,
    flags: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Reads Metadata/ from input_file, appends step provenance, merges flags, and writes into output_file."""
    if not output_file or not os.path.isfile(output_file):
        return {}
    meta = read_root_metadata(input_file) if input_file else {}
    meta.setdefault("SchemaVersion", "1.0")
    meta.setdefault("Provenance", [])
    entry: Dict[str, Any] = {
        "step": step,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    if extra:
        entry.update(extra)
    meta["Provenance"].append(entry)
    if flags:
        meta.setdefault("Flags", {}).update(flags)

    lower = output_file.lower()
    if lower.endswith(".parquet") or lower.endswith(".pqt"):
        write_parquet_metadata(output_file, meta)
    elif lower.endswith(".root"):
        write_root_metadata(output_file, meta)
    return meta
