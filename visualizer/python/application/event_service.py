"""Event loading service for HIT and ESD ROOT files."""

from typing import Any, Dict, Optional

from visualizer.domain.event import EventCell, EventPayload, EventSeed


class EventService:
    """Wraps visualizer.core.event_loader to expose typed EventPayload objects."""

    def __init__(self, event_file: Optional[str] = None, geometry_raw: Optional[Dict[str, Any]] = None) -> None:
        self._event_file = event_file
        self._geometry_raw = geometry_raw or {}
        self._loader: Any = None
        self._last_error: str = ""
        if event_file:
            self.load_file(event_file)

    def load_file(self, event_file: str) -> Dict[str, Any]:
        """Loads a HIT or ESD ROOT file and returns its metadata summary."""
        self._event_file = event_file
        self._last_error = ""
        try:
            from visualizer.application.event_loader import EventLoader

            self._loader = EventLoader(event_file, self._geometry_raw)
        except Exception as exc:
            self._loader = None
            self._last_error = str(exc)
        return self.info()

    @property
    def is_loaded(self) -> bool:
        """Returns True if a ROOT event file is currently loaded."""
        return self._loader is not None

    def info(self) -> Dict[str, Any]:
        """Returns status, file path, event count, and source type (HIT/ESD)."""
        if not self._loader:
            return {
                "loaded": False,
                "file": self._event_file or "",
                "total_events": 0,
                "source_type": "",
                "error": self._last_error,
            }
        return {
            "loaded": True,
            "file": self._event_file or "",
            "total_events": int(getattr(self._loader, "num_events", getattr(self._loader, "n_events", 0))),
            "source_type": str(getattr(self._loader, "source_type", getattr(self._loader, "tier", "ESD"))),
            "error": "",
        }

    def get_event(self, event_idx: int, min_energy_mev: float = 50.0) -> EventPayload:
        """Reads a single event by index, filtering cells below min_energy_mev."""
        if not self._loader:
            return EventPayload(event_idx=event_idx, total_events=0, source_type="")
        raw = self._loader.get_event(event_idx, min_energy_mev=min_energy_mev)
        cells = [
            EventCell(
                layer=str(c.get("layer", c.get("sampling", "Calo"))),
                eta=float(c.get("eta", 0.0)),
                phi=float(c.get("phi", 0.0)),
                deta=float(c.get("deta", 0.025)),
                dphi=float(c.get("dphi", 0.025)),
                energy=float(c.get("energy", c.get("e", 0.0))),
                et=float(c.get("et", c.get("energy", c.get("e", 0.0)))),
                rmin=float(c.get("rmin", 0.0)),
                rmax=float(c.get("rmax", 0.0)),
                zmin=float(c.get("zmin", 0.0)),
                zmax=float(c.get("zmax", 0.0)),
                is_barrel=bool(c.get("is_barrel", True)),
            )
            for c in raw.get("cells", [])
        ]
        seeds = [
            EventSeed(
                seed_id=int(s.get("id", idx)),
                eta=float(s.get("eta", 0.0)),
                phi=float(s.get("phi", 0.0)),
                et_gev=float(s.get("et", 0.0)) / 1000.0,
                pdg_id=s.get("pdg_id"),
            )
            for idx, s in enumerate(raw.get("seeds", []))
        ]
        total_gev = sum(c.energy for c in cells) / 1000.0
        return EventPayload(
            event_idx=event_idx,
            total_events=int(getattr(self._loader, "num_events", 0)),
            source_type=str(getattr(self._loader, "source_type", "ESD")),
            total_energy_gev=round(total_gev, 3),
            cells=cells,
            seeds=seeds,
        )
