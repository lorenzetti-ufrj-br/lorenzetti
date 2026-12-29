"""Event display endpoints (HIT / ESD), host file browser, and local upload."""

import os
from pathlib import Path
import tempfile
from typing import Optional

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

router = APIRouter()


class LoadEventRequest(BaseModel):
    filepath: str


@router.get("/events/info")
def events_info(request: Request):
    return request.app.state.event_service.info()


@router.get("/events/browse")
def browse_host_directory(path: Optional[str] = Query(default=None)):
    """Lists subdirectories and .root files in the requested host directory (defaults to server cwd)."""
    target = Path(path).expanduser().resolve() if path else Path(os.getcwd()).resolve()
    if target.is_file():
        target = target.parent
    if not target.is_dir():
        target = Path(os.getcwd()).resolve()

    dirs = []
    files = []
    try:
        for entry in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                dirs.append({"name": entry.name, "path": str(entry)})
            elif entry.is_file() and entry.suffix.lower() == ".root":
                try:
                    size_mb = round(entry.stat().st_size / (1024 * 1024), 2)
                except OSError:
                    size_mb = 0.0
                files.append({"name": entry.name, "path": str(entry), "size_mb": size_mb})
    except PermissionError:
        pass

    parent = str(target.parent) if target.parent != target else None
    return {
        "cwd": str(target),
        "parent": parent,
        "dirs": dirs,
        "files": files,
    }


@router.post("/events/load")
def load_event_file(body: LoadEventRequest, request: Request):
    return request.app.state.event_service.load_file(body.filepath)


@router.post("/events/upload")
async def upload_event_file(request: Request, filename: str = Query(default="uploaded.root")):
    """Receives a .root file uploaded from the user's local machine (raw body, no python-multipart needed)."""
    upload_dir = Path(tempfile.gettempdir()) / "geoview_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename or "uploaded.root").name
    dest = upload_dir / safe_name
    content = await request.body()
    dest.write_bytes(content)
    return request.app.state.event_service.load_file(str(dest))


@router.get("/events/{event_idx}")
def get_event(
    event_idx: int,
    request: Request,
    min_energy_mev: float = Query(default=50.0, ge=0.0),
):
    payload = request.app.state.event_service.get_event(event_idx, min_energy_mev=min_energy_mev)
    return payload.model_dump()
