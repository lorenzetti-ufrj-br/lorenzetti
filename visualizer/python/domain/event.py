"""Pure event display domain models (HIT / ESD cells and seeds)."""

from typing import List, Optional
from pydantic import BaseModel, Field


class EventCell(BaseModel):
    """Single energized calorimeter cell or hit."""

    layer: str
    eta: float
    phi: float
    deta: float = 0.025
    dphi: float = 0.025
    energy: float
    et: float = 0.0
    rmin: float = 0.0
    rmax: float = 0.0
    zmin: float = 0.0
    zmax: float = 0.0
    is_barrel: bool = True


class EventSeed(BaseModel):
    """Event seed / truth particle summary."""

    seed_id: int = 0
    eta: float = 0.0
    phi: float = 0.0
    et_gev: float = 0.0
    pdg_id: Optional[int] = None


class EventPayload(BaseModel):
    """Complete event payload returned by the API."""

    event_idx: int
    total_events: int
    source_type: str = "ESD"
    total_energy_gev: float = 0.0
    cells: List[EventCell] = Field(default_factory=list)
    seeds: List[EventSeed] = Field(default_factory=list)
