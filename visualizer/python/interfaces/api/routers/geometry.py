"""Geometry endpoints."""

from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/geometry")
def get_geometry(request: Request):
    svc = request.app.state.geometry_service
    draw = request.app.state.drawing_service
    vols = svc.volumes()
    return {
        "summary": svc.summary(),
        "groups": [g.model_dump() for g in svc.groups()],
        "volumes": [v.model_dump() for v in vols],
        "default_labels": [l.model_dump() for l in draw.default_labels(vols)],
        "default_dimensions": [d.model_dump() for d in draw.default_dimensions(vols)],
    }
