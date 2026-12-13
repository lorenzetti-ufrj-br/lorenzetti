"""FastAPI app factory wiring Geometry, Event, Drawing, and Export services."""

from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from visualizer.application import (
    DrawingService,
    EventService,
    ExportService,
    GeometryService,
)
from visualizer.interfaces.api.routers import events, export, geometry, layouts


def create_api_app(
    geometry_path: str,
    event_file: Optional[str] = None,
) -> FastAPI:
    app = FastAPI(title="Lorenzetti GeoView API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    geo_svc = GeometryService(geometry_path)
    evt_svc = EventService(event_file=event_file, geometry_raw=geo_svc.raw)
    draw_svc = DrawingService()
    exp_svc = ExportService()

    app.state.geometry_service = geo_svc
    app.state.event_service = evt_svc
    app.state.drawing_service = draw_svc
    app.state.export_service = exp_svc

    app.include_router(geometry.router, prefix="/api", tags=["geometry"])
    app.include_router(events.router, prefix="/api", tags=["events"])
    app.include_router(export.router, prefix="/api", tags=["export"])
    app.include_router(layouts.router, prefix="/api", tags=["layouts"])

    @app.get("/api/health")
    def health():
        return {"status": "ok", "detector": geo_svc.detector_name, "version": geo_svc.version}

    return app
