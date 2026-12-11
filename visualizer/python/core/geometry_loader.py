"""
geometry_loader.py - Loads canonical Lorenzetti geometry JSON and classifies subsystem groups.
"""

from typing import Any, Dict, List, Tuple
import json


def classify_volume_group(volume: Dict[str, Any]) -> str:
    """Classifies a volume dictionary into a canonical subsystem group."""
    name = str(volume.get("name", ""))
    upper = name.upper()
    if "SOLENOID" in upper:
        return "Solenoid"
    if "CRYO" in upper or "BOUNDARY" in upper:
        return "Cryostat"
    if "CRACK" in upper or upper.startswith("DM::"):
        return "Cracks"
    if "FCAL" in upper and "HEC" not in upper:
        return "FCAL"
    if "HEC" in upper:
        return "HEC"
    if "EMEC" in upper or "PSE" in upper:
        return "EMEC"
    if "TILE" in upper:
        return "TILE"
    if "EMB" in upper or "PSB" in upper:
        return "EMB"
    return "Other"


def volume_bounds(volume: Dict[str, Any]) -> Tuple[float, float, float, float]:
    """Returns (rmin, rmax, zmin, zmax) in mm for both tubular and polycone volumes."""
    if volume.get("plates") == "Polycone" and volume.get("polycone"):
        pc = volume["polycone"]
        zs = pc.get("z", [0.0])
        rmins = pc.get("rmin", [0.0])
        rmaxs = pc.get("rmax", [0.0])
        return float(min(rmins)), float(max(rmaxs)), float(min(zs)), float(max(zs))
    geom = volume.get("geometry", {})
    rmin = float(geom.get("rmin", 0.0))
    rmax = float(geom.get("rmax", 0.0))
    z_size = float(geom.get("z_size", 0.0))
    center = geom.get("center", [0.0, 0.0, 0.0])
    zc = float(center[2]) if len(center) >= 3 else 0.0
    return rmin, rmax, zc - 0.5 * z_size, zc + 0.5 * z_size


def load_geometry(filepath: str) -> Dict[str, Any]:
    """Loads a geometry JSON file and enriches volumes with group and bounds metadata."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    groups: Dict[str, List[str]] = {}
    for vol in data.get("volumes", []):
        grp = classify_volume_group(vol)
        rmin, rmax, zmin, zmax = volume_bounds(vol)
        vol["group"] = grp
        vol["bounds"] = {"rmin": rmin, "rmax": rmax, "zmin": zmin, "zmax": zmax}
        groups.setdefault(grp, []).append(vol["name"])

    data["groups"] = groups
    return data
