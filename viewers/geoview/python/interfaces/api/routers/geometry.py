"""Geometry endpoints: inspect, browse host directories for JSONs, and load dynamically."""

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter()


class LoadGeometryRequest(BaseModel):
    path: str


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


@router.get("/geometry/browse")
def browse_geometry(request: Request, path: Optional[str] = None):
    svc = request.app.state.geometry_service
    if path:
        target = Path(path).expanduser().resolve()
    elif svc.geometry_path:
        target = Path(svc.geometry_path).resolve().parent
    else:
        target = Path.cwd().resolve()

    if not target.is_dir():
        raise HTTPException(status_code=404, detail=f"Directory not found: {target}")

    dirs, files = [], []
    try:
        for child in sorted(target.iterdir(), key=lambda p: p.name.lower()):
            if child.name.startswith("."):
                continue
            if child.is_dir():
                dirs.append({"name": child.name, "path": str(child)})
            elif child.is_file() and child.suffix.lower() == ".json":
                files.append({"name": child.name, "path": str(child), "size": child.stat().st_size})
    except PermissionError:
        pass

    shortcuts = []
    for cand in (
        Path.cwd() / "build" / "data" / "GALTIC",
        Path.cwd() / "build" / "data" / "ATLAS",
        Path.cwd() / "geometry" / "GALTIC" / "data",
        Path.cwd() / "geometry" / "ATLAS" / "data",
    ):
        if cand.is_dir():
            shortcuts.append({"name": str(cand.relative_to(Path.cwd())), "path": str(cand.resolve())})

    return {
        "current": str(target),
        "parent": str(target.parent) if target.parent != target else None,
        "dirs": dirs,
        "files": files,
        "shortcuts": shortcuts,
    }


@router.post("/geometry/load")
def load_geometry(request: Request, body: LoadGeometryRequest):
    svc = request.app.state.geometry_service
    target = Path(body.path).expanduser().resolve()
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Geometry JSON not found: {target}")
    try:
        svc.load_path(str(target))
        if hasattr(request.app.state, "event_service") and request.app.state.event_service is not None:
            request.app.state.event_service.geometry_raw = svc.raw
        return get_geometry(request)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
