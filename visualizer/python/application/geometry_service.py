"""Geometry loading and subsystem grouping service."""

from pathlib import Path
from typing import Any, Dict, List, Optional
import json

from visualizer.domain.geometry import VolumeBounds, SubsystemGroup, classify_volume_group
from visualizer.domain.palettes import get_preset_colors


class GeometryService:
    """Loads detector geometry JSON and exposes normalized volumes and subsystem groups."""

    def __init__(self, geometry_path: str) -> None:
        self.geometry_path = str(geometry_path)
        self._raw: Dict[str, Any] = {}
        self._volumes: List[VolumeBounds] = []
        self._groups: List[SubsystemGroup] = []
        self._detector_name: str = "Detector"
        self._version: str = "1"
        self.reload()

    def reload(self) -> None:
        """Reloads the geometry JSON from disk and rebuilds volumes and subsystem groups."""
        path = Path(self.geometry_path)
        if not path.is_file():
            raise FileNotFoundError(f"Geometry JSON not found: {self.geometry_path}")
        with path.open("r", encoding="utf-8") as fh:
            self._raw = json.load(fh)

        self._detector_name = str(self._raw.get("detector", self._raw.get("name", path.stem)))
        self._version = str(self._raw.get("version", "1"))
        palette = get_preset_colors("atlas_classic")

        volumes: List[VolumeBounds] = []
        group_map: Dict[str, List[str]] = {}

        raw_vols = self._extract_raw_volumes(self._raw)
        for item in raw_vols:
            name = str(item.get("name", item.get("Name", "Volume")))
            group = str(item.get("group") or classify_volume_group(name))
            rmin = float(item.get("rmin", item.get("RMin", 0.0)))
            rmax = float(item.get("rmax", item.get("RMax", 0.0)))
            zmin = float(item.get("zmin", item.get("ZMin", 0.0)))
            zmax = float(item.get("zmax", item.get("ZMax", item.get("Length", 0.0) / 2.0)))
            if zmax < zmin:
                zmin, zmax = zmax, zmin
            if zmin == 0.0 and zmax > 0.0 and item.get("symmetric", True):
                zmin = -zmax

            vol = VolumeBounds(
                name=name,
                group=group,
                rmin=rmin,
                rmax=rmax,
                zmin=zmin,
                zmax=zmax,
                color=str(item.get("color") or palette.get(group, palette["Other"])),
                is_solenoid=(group == "Solenoid" or "SOLENOID" in name.upper()),
                has_grid=bool(item.get("deta") or item.get("eta_bins")),
                deta=item.get("deta"),
                dphi=item.get("dphi"),
                eta_bins=list(item.get("eta_bins", []) or []),
            )
            volumes.append(vol)
            group_map.setdefault(group, []).append(name)

        self._volumes = volumes
        self._groups = [
            SubsystemGroup(
                name=g,
                color=palette.get(g, palette["Other"]),
                visible=True,
                volumes=vnames,
            )
            for g, vnames in group_map.items()
        ]

    @staticmethod
    def _extract_raw_volumes(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extracts a flat list of volume dicts from Lorenzetti v1/v2 geometry JSON."""
        if isinstance(raw.get("volumes"), list):
            return raw["volumes"]
        out: List[Dict[str, Any]] = []
        for key in ("subsystems", "detectors", "samplings", "layers", "dead_materials"):
            entries = raw.get(key)
            if isinstance(entries, list):
                for entry in entries:
                    if isinstance(entry, dict):
                        if "volumes" in entry and isinstance(entry["volumes"], list):
                            out.extend(entry["volumes"])
                        else:
                            out.append(entry)
        return out

    @property
    def detector_name(self) -> str:
        """Returns the detector identifier declared in the geometry JSON."""
        return self._detector_name

    @property
    def version(self) -> str:
        """Returns the geometry version string."""
        return self._version

    @property
    def raw(self) -> Dict[str, Any]:
        """Returns the raw parsed JSON dictionary."""
        return self._raw

    def volumes(self) -> List[VolumeBounds]:
        """Returns a shallow copy of all normalized detector volumes."""
        return list(self._volumes)

    def groups(self) -> List[SubsystemGroup]:
        """Returns a shallow copy of all grouped detector subsystems."""
        return list(self._groups)

    def summary(self) -> Dict[str, Any]:
        """Computes summary KPIs (volume count, group count, R_max, and total L_Z)."""
        rmax = max((v.rmax for v in self._volumes), default=0.0)
        zmax = max((max(abs(v.zmin), abs(v.zmax)) for v in self._volumes), default=0.0)
        return {
            "detector": self._detector_name,
            "version": self._version,
            "file": Path(self.geometry_path).name,
            "num_volumes": len(self._volumes),
            "num_groups": len(self._groups),
            "rmax_mm": round(rmax, 1),
            "lz_mm": round(2.0 * zmax, 1),
        }
