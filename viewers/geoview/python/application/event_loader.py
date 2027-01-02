"""
event_loader.py - Reads Lorenzetti HIT or ESD ROOT files (CollectionTree)
for 3D/2D Event Display visualization.
"""

from typing import Any, Dict, List, Optional
import os


class EventLoader:
    """Loads calorimeter hits (HIT) or digitized cells (ESD) from a ROOT file."""

    def __init__(self, filepath: str, geometry_raw: Optional[Dict[str, Any]] = None) -> None:
        self.filepath = os.path.abspath(filepath)
        if not os.path.isfile(self.filepath):
            raise FileNotFoundError(f"Event ROOT file not found: {self.filepath}")

        self._sampling_bounds: Dict[int, Dict[str, Any]] = {}
        for vol in (geometry_raw or {}).get("volumes", []):
            ro = vol.get("readout")
            geom = vol.get("geometry")
            if not isinstance(ro, dict) or not isinstance(geom, dict):
                continue
            try:
                samp_id = int(ro["sampling"])
            except (KeyError, TypeError, ValueError):
                continue
            cz = float((geom.get("center") or [0.0, 0.0, 0.0])[2])
            zs = float(geom.get("z_size", 0.0))
            self._sampling_bounds.setdefault(
                samp_id,
                {
                    "layer": str(vol.get("name", f"Sampling_{samp_id}")),
                    "rmin": float(geom.get("rmin", 0.0)),
                    "rmax": float(geom.get("rmax", 0.0)),
                    "zmin": cz - 0.5 * zs,
                    "zmax": cz + 0.5 * zs,
                    "is_barrel": abs(cz) < 1e-3,
                },
            )

        import ROOT

        ROOT.gSystem.Load("liblorenzetti")
        self._file = ROOT.TFile.Open(self.filepath, "READ")
        if not self._file or self._file.IsZombie():
            raise RuntimeError(f"Cannot open ROOT file: {self.filepath}")

        self._tree = self._file.Get("CollectionTree")
        if not self._tree:
            raise RuntimeError(f"CollectionTree not found in: {self.filepath}")

        self.n_events: int = int(self._tree.GetEntries())
        self.num_events: int = self.n_events
        branches = {b.GetName() for b in self._tree.GetListOfBranches()}
        if "CaloCellContainer_Cells" in branches:
            self.tier = "ESD"
        elif "CaloHitContainer_Hits" in branches:
            self.tier = "HIT"
        else:
            self.tier = "UNKNOWN"
        self.source_type: str = self.tier

    def info(self) -> Dict[str, Any]:
        """Returns file summary metadata."""
        return {
            "filepath": self.filepath,
            "filename": os.path.basename(self.filepath),
            "tier": self.tier,
            "n_events": self.n_events,
        }

    def get_event(self, idx: int = 0, min_energy_mev: float = 10.0) -> Dict[str, Any]:
        """Returns active cells/hits above min_energy_mev and event seeds for entry idx."""
        if self.n_events == 0:
            return {"event": 0, "tier": self.tier, "cells": [], "seeds": [], "max_e": 0.0}
        idx = max(0, min(int(idx), self.n_events - 1))
        self._tree.GetEntry(idx)

        cells: List[Dict[str, Any]] = []
        max_e = 0.0

        if self.tier == "ESD":
            cell_vec = self._tree.CaloCellContainer_Cells
            desc_vec = getattr(self._tree, "CaloDetDescriptorContainer_CaloDetDescriptors", None)
            n_desc = desc_vec.size() if desc_vec else 0
            for i in range(cell_vec.size()):
                c = cell_vec[i]
                e = float(c.e)
                if e < min_energy_mev:
                    continue
                d_idx = int(getattr(c, "descriptor_index", i))
                sampling = int(desc_vec[d_idx].sampling) if (desc_vec and 0 <= d_idx < n_desc) else -1
                max_e = max(max_e, e)
                b = self._sampling_bounds.get(sampling, {})
                cells.append(
                    {
                        "layer": b.get("layer", f"Sampling_{sampling}"),
                        "eta": float(c.eta),
                        "phi": float(c.phi),
                        "deta": float(c.deta),
                        "dphi": float(c.dphi),
                        "e": e,
                        "energy": e,
                        "sampling": sampling,
                        "rmin": b.get("rmin", 0.0),
                        "rmax": b.get("rmax", 0.0),
                        "zmin": b.get("zmin", 0.0),
                        "zmax": b.get("zmax", 0.0),
                        "is_barrel": b.get("is_barrel", True),
                    }
                )
        elif self.tier == "HIT":
            hit_vec = self._tree.CaloHitContainer_Hits
            for i in range(hit_vec.size()):
                h = hit_vec[i]
                e = float(sum(h.edep)) if hasattr(h, "edep") else 0.0
                if e < min_energy_mev:
                    continue
                sampling = int(h.sampling)
                b = self._sampling_bounds.get(sampling, {})
                max_e = max(max_e, e)
                cells.append(
                    {
                        "layer": b.get("layer", f"Sampling_{sampling}"),
                        "eta": float(h.eta),
                        "phi": float(h.phi),
                        "deta": float(h.deta),
                        "dphi": float(h.dphi),
                        "e": e,
                        "energy": e,
                        "sampling": sampling,
                        "rmin": b.get("rmin", 0.0),
                        "rmax": b.get("rmax", 0.0),
                        "zmin": b.get("zmin", 0.0),
                        "zmax": b.get("zmax", 0.0),
                        "is_barrel": b.get("is_barrel", True),
                    }
                )

        seeds: List[Dict[str, float]] = []
        if hasattr(self._tree, "SeedContainer_Seeds"):
            s_vec = self._tree.SeedContainer_Seeds
            for i in range(s_vec.size()):
                s = s_vec[i]
                seeds.append({"eta": float(s.eta), "phi": float(s.phi), "etot": float(getattr(s, "etot", 0.0))})

        return {
            "event": idx,
            "n_events": self.n_events,
            "tier": self.tier,
            "cells": cells,
            "seeds": seeds,
            "max_e": max_e,
        }
