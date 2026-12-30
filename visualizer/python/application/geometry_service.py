"""Geometry loading and subsystem grouping service."""

from pathlib import Path
from typing import Any, Dict, List, Optional
import json

from visualizer.domain.geometry import ReadoutSegmentBounds, VolumeBounds, SubsystemGroup, classify_volume_group
from visualizer.domain.palettes import get_preset_colors


class GeometryService:
    """Loads detector geometry JSON and exposes normalized volumes and subsystem groups."""

    def __init__(self, geometry_path: Optional[str] = None) -> None:
        self.geometry_path: Optional[str] = str(geometry_path) if geometry_path else None
        self._raw: Dict[str, Any] = {}
        self._volumes: List[VolumeBounds] = []
        self._groups: List[SubsystemGroup] = []
        self._detector_name: str = "No Detector"
        self._version: str = "-"
        if self.geometry_path:
            self.reload()

    def load_path(self, geometry_path: str) -> None:
        """Switch to a new geometry JSON path and reload."""
        self.geometry_path = str(geometry_path)
        self.reload()

    def reload(self) -> None:
        """Reloads the geometry JSON from disk and rebuilds volumes and subsystem groups."""
        if not self.geometry_path:
            self._raw = {}
            self._volumes = []
            self._groups = []
            self._detector_name = "No Detector"
            self._version = "-"
            return
        path = Path(self.geometry_path)
        if not path.is_file():
            raise FileNotFoundError(f"Geometry JSON not found: {self.geometry_path}")
        with path.open("r", encoding="utf-8") as fh:
            self._raw = json.load(fh)

        meta = self._raw.get("metadata", {}) if isinstance(self._raw.get("metadata"), dict) else {}
        self._detector_name = str(
            meta.get("detector")
            or self._raw.get("detector")
            or self._raw.get("name")
            or path.stem
        )
        self._version = str(meta.get("version") or self._raw.get("version") or "1")
        palette = get_preset_colors("atlas_classic")

        volumes: List[VolumeBounds] = []
        group_map: Dict[str, List[str]] = {}

        raw_vols = self._extract_raw_volumes(self._raw)
        for item in raw_vols:
            name = str(item.get("name", item.get("Name", "Volume")))
            group = str(item.get("group") or classify_volume_group(name))
            geom = item.get("geometry", {}) if isinstance(item.get("geometry"), dict) else {}
            readout = item.get("readout", {}) if isinstance(item.get("readout"), dict) else {}

            rmin = float(geom.get("rmin", item.get("rmin", item.get("RMin", 0.0))))
            rmax = float(geom.get("rmax", item.get("rmax", item.get("RMax", 0.0))))

            if "z_size" in geom:
                z_size = float(geom["z_size"])
                center = geom.get("center", [0.0, 0.0, 0.0]) or [0.0, 0.0, 0.0]
                cz = float(center[2]) if len(center) >= 3 else 0.0
                zmin = cz - 0.5 * z_size
                zmax = cz + 0.5 * z_size
            else:
                zmin = float(geom.get("zmin", item.get("zmin", item.get("ZMin", 0.0))))
                zmax = float(
                    geom.get("zmax", item.get("zmax", item.get("ZMax", item.get("Length", 0.0) / 2.0)))
                )
                if zmax < zmin:
                    zmin, zmax = zmax, zmin
                if zmin == 0.0 and zmax > 0.0 and item.get("symmetric", True):
                    zmin = -zmax

            deta = readout.get("delta_eta", item.get("deta"))
            dphi = readout.get("delta_phi", item.get("dphi"))

            segments: List[ReadoutSegmentBounds] = []
            raw_readouts = item.get("readouts")
            if isinstance(raw_readouts, list) and raw_readouts:
                for seg in raw_readouts:
                    if not isinstance(seg, dict):
                        continue
                    s_deta = seg.get("delta_eta")
                    s_dphi = seg.get("delta_phi")
                    if s_deta is not None and s_dphi is not None:
                        segments.append(
                            ReadoutSegmentBounds(
                                eta_min=float(seg["eta_min"]) if seg.get("eta_min") is not None else None,
                                eta_max=float(seg["eta_max"]) if seg.get("eta_max") is not None else None,
                                deta=float(s_deta),
                                dphi=float(s_dphi),
                            )
                        )
            elif deta is not None and dphi is not None:
                segments.append(ReadoutSegmentBounds(deta=float(deta), dphi=float(dphi)))

            vol = VolumeBounds(
                name=name,
                group=group,
                rmin=rmin,
                rmax=rmax,
                zmin=zmin,
                zmax=zmax,
                color=str(item.get("color") or palette.get(group, palette["Other"])),
                is_solenoid=(group == "Solenoid" or "SOLENOID" in name.upper()),
                has_grid=bool(segments or deta or item.get("eta_bins")),
                deta=float(deta) if deta is not None else None,
                dphi=float(dphi) if dphi is not None else None,
                segments=segments,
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
            "file": Path(self.geometry_path).name if self.geometry_path else "",
            "num_volumes": len(self._volumes),
            "num_groups": len(self._groups),
            "rmax_mm": round(rmax, 1),
            "lz_mm": round(2.0 * zmax, 1),
        }
