"""
api.py - FastAPI REST endpoints for geometry serving, 2D scene generation,
layout save/load, and 1:1 vector PDF/SVG/PNG export.
"""

from typing import Any, Dict, Literal, Optional
import io
import json
import os
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from visualizer.core.event_loader import EventLoader
from visualizer.core.geometry_loader import load_geometry
from visualizer.core.models import DrawingConfig
from visualizer.exporter.pdf_exporter import VectorPdfExporter
from visualizer.viewer.scene_2d import build_default_2d_config
from visualizer.viewer.scene_3d import build_3d_scene_payload


def create_api_router(geometry_file: str, event_file: Optional[str] = None) -> APIRouter:
    """Creates a FastAPI APIRouter bound to the given geometry JSON and optional ROOT event file."""
    router = APIRouter(prefix="/api", tags=["visualizer"])
    loader = EventLoader(event_file) if event_file else None
    state: Dict[str, Any] = {"geometry_file": geometry_file, "event_loader": loader}

    def _get_geometry() -> Dict[str, Any]:
        path = state["geometry_file"]
        if not path or not os.path.isfile(path):
            raise HTTPException(status_code=404, detail=f"Geometry file not found: {path}")
        return load_geometry(path)

    @router.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok", "geometry_file": state["geometry_file"]}

    @router.get("/geometry")
    def get_geometry() -> Dict[str, Any]:
        return build_3d_scene_payload(_get_geometry())

    @router.get("/scene/2d")
    def get_scene_2d(
        view: Literal["rz", "xy"] = Query("rz"),
        z_slice_mm: float = Query(0.0),
    ) -> Dict[str, Any]:
        cfg = build_default_2d_config(_get_geometry(), view=view, z_slice_mm=z_slice_mm)
        return cfg.model_dump()

    @router.get("/event/info")
    def get_event_info() -> Dict[str, Any]:
        ev_loader = state.get("event_loader")
        if ev_loader is None:
            return {"loaded": False, "n_events": 0, "tier": "NONE", "filename": ""}
        info = ev_loader.info()
        info["loaded"] = True
        return info

    @router.get("/event")
    def get_event(
        idx: int = Query(0),
        min_e: float = Query(50.0),
    ) -> Dict[str, Any]:
        ev_loader = state.get("event_loader")
        if ev_loader is None:
            return {"event": 0, "n_events": 0, "tier": "NONE", "cells": [], "seeds": [], "max_e": 0.0}
        return ev_loader.get_event(idx=idx, min_energy_mev=min_e)

    @router.post("/export_pdf")
    def export_pdf(config: DrawingConfig) -> Response:
        geom = _get_geometry()
        event_data = None
        ev_loader = state.get("event_loader")
        if ev_loader is not None and config.event_index is not None:
            event_data = ev_loader.get_event(idx=config.event_index, min_energy_mev=config.min_energy_mev)
        exporter = VectorPdfExporter(geom)
        buf = io.BytesIO()
        exporter.export(config, buf, event_data=event_data)
        buf.seek(0)
        media_types = {
            "pdf": "application/pdf",
            "svg": "image/svg+xml",
            "png": "image/png",
        }
        ext = config.output_format
        det_name = geom.get("metadata", {}).get("detector", "detector").lower()
        filename = f"{det_name}_{config.view}.{ext}"
        return Response(
            content=buf.getvalue(),
            media_type=media_types.get(ext, "application/pdf"),
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @router.post("/layout/save")
    def save_layout(payload: Dict[str, Any]) -> Dict[str, str]:
        filepath = str(payload.get("filepath", "")).strip()
        if not filepath:
            raise HTTPException(status_code=400, detail="Missing 'filepath' in payload.")
        cfg = DrawingConfig.model_validate(payload.get("config", {}))
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(cfg.model_dump(), f, indent=2)
        return {"status": "ok", "path": filepath}

    @router.get("/layout/load")
    def load_layout(path: str = Query(...)) -> Dict[str, Any]:
        if not os.path.isfile(path):
            raise HTTPException(status_code=404, detail=f"Layout file not found: {path}")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return DrawingConfig.model_validate(data).model_dump()

    return router
