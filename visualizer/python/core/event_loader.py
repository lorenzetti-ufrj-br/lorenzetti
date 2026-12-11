"""
event_loader.py - Reads Lorenzetti HIT or ESD ROOT files (CollectionTree)
for 3D/2D Event Display visualization.
"""

from typing import Any, Dict, List, Optional
import os


class EventLoader:
    """Loads calorimeter hits (HIT) or digitized cells (ESD) from a ROOT file."""

    def __init__(self, filepath: str) -> None:
        self.filepath = os.path.abspath(filepath)
        if not os.path.isfile(self.filepath):
            raise FileNotFoundError(f"Event ROOT file not found: {self.filepath}")

        import ROOT

        ROOT.gSystem.Load("liblorenzetti")
        self._file = ROOT.TFile.Open(self.filepath, "READ")
        if not self._file or self._file.IsZombie():
            raise RuntimeError(f"Cannot open ROOT file: {self.filepath}")

        self._tree = self._file.Get("CollectionTree")
        if not self._tree:
            raise RuntimeError(f"CollectionTree not found in: {self.filepath}")

        self.n_events: int = int(self._tree.GetEntries())
        branches = {b.GetName() for b in self._tree.GetListOfBranches()}
        if "CaloCellContainer_Cells" in branches:
            self.tier = "ESD"
        elif "CaloHitContainer_Hits" in branches:
            self.tier = "HIT"
        else:
            self.tier = "UNKNOWN"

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
                cells.append(
                    {
                        "eta": float(c.eta),
                        "phi": float(c.phi),
                        "deta": float(c.deta),
                        "dphi": float(c.dphi),
                        "e": e,
                        "sampling": sampling,
                    }
                )
        elif self.tier == "HIT":
            hit_vec = self._tree.CaloHitContainer_Hits
            for i in range(hit_vec.size()):
                h = hit_vec[i]
                e = float(sum(h.edep)) if hasattr(h, "edep") else 0.0
                if e < min_energy_mev:
                    continue
                max_e = max(max_e, e)
                cells.append(
                    {
                        "eta": float(h.eta),
                        "phi": float(h.phi),
                        "deta": float(h.deta),
                        "dphi": float(h.dphi),
                        "e": e,
                        "sampling": int(h.sampling),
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
