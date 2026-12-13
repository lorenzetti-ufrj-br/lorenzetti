"""Event display endpoints (HIT / ESD)."""

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

router = APIRouter()


class LoadEventRequest(BaseModel):
    filepath: str


@router.get("/events/info")
def events_info(request: Request):
    return request.app.state.event_service.info()


@router.post("/events/load")
def load_event_file(body: LoadEventRequest, request: Request):
    return request.app.state.event_service.load_file(body.filepath)


@router.get("/events/{event_idx}")
def get_event(
    event_idx: int,
    request: Request,
    min_energy_mev: float = Query(default=50.0, ge=0.0),
):
    payload = request.app.state.event_service.get_event(event_idx, min_energy_mev=min_energy_mev)
    return payload.model_dump()
