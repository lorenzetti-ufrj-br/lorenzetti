"""Vector export endpoint (PDF / SVG / PNG)."""

from fastapi import APIRouter, Request
from fastapi.responses import Response

from visualizer.domain.drawing import ExportRequest

router = APIRouter()


@router.post("/export")
def export_figure(req: ExportRequest, request: Request):
    geo_svc = request.app.state.geometry_service
    evt_svc = request.app.state.event_service
    exp_svc = request.app.state.export_service

    event_payload = None
    if req.show_event and req.event_idx is not None and evt_svc.is_loaded:
        event_payload = evt_svc.get_event(req.event_idx, min_energy_mev=req.drawing.min_energy_mev)

    data, mime = exp_svc.export_bytes(
        req=req,
        volumes=geo_svc.volumes(),
        detector_name=geo_svc.detector_name,
        event=event_payload,
    )
    ext = "pdf" if (req.view == "report" and req.fmt == "pdf") else req.fmt
    filename = f"{geo_svc.detector_name}_{req.view}.{ext}"
    return Response(
        content=data,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
