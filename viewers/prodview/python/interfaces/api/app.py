"""FastAPI application factory for the BigPanDA-lite Production Monitor."""

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ...application.monitor_service import MonitorService
from ...domain.models import CancelRequest, CleanRequest, RetryRequest


class RootDirRequest(BaseModel):
    path: str


def create_app(
    root_dir: Path,
    read_only: bool = False,
    dev_theme: bool = False,
    theme_path: Optional[Path] = None,
) -> FastAPI:
    service = MonitorService(root_dir=root_dir, read_only=read_only, dev_theme=dev_theme, theme_path=theme_path)
    app = FastAPI(title="Lorenzetti Production Monitor (BigPanDA-lite)", version="1.0.0")
    web_dir = Path(__file__).resolve().parent.parent / "web"

    @app.get("/api/fs/browse")
    def fs_browse(path: Optional[str] = None):
        try:
            return service.browse_directory(path)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.post("/api/root")
    def set_root(body: RootDirRequest):
        try:
            return service.set_root_dir(Path(body.path))
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns")
    def list_campaigns():
        return service.get_global_overview()

    @app.get("/api/campaigns/{name}/summary")
    def campaign_summary(name: str):
        try:
            cfg = service.get_campaign_or_raise(name)
            return service.get_campaign_summary(cfg)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns/{name}/config")
    def campaign_config(name: str):
        try:
            return service.get_config(name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns/{name}/jobs")
    def campaign_jobs(
        name: str,
        state: Optional[str] = None,
        stage: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ):
        try:
            total, items = service.get_jobs(name, state=state, stage=stage, limit=limit, offset=offset)
            return {"total": total, "items": items}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns/{name}/jobs/{task_id}")
    def job_detail(name: str, task_id: int):
        try:
            return service.get_job(name, task_id)
        except (KeyError, IndexError) as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns/{name}/jobs/{task_id}/logs/{stage}", response_class=PlainTextResponse)
    def job_log(name: str, task_id: int, stage: str):
        try:
            return service.get_job_log(name, task_id, stage)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/campaigns/{name}/errors")
    def campaign_errors(name: str):
        try:
            return service.get_errors(name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.post("/api/campaigns/{name}/retry")
    def retry(name: str, body: RetryRequest):
        try:
            return service.retry_campaign(name, jobs=body.jobs, mem=body.mem, time_limit=body.time, queue=body.queue)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/api/campaigns/{name}/cancel")
    def cancel(name: str, body: CancelRequest):
        try:
            return service.cancel_campaign(name, jobs=body.jobs)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @app.post("/api/campaigns/{name}/hold")
    def hold(name: str):
        try:
            return service.hold_or_release(name, "hold")
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @app.post("/api/campaigns/{name}/release")
    def release(name: str):
        try:
            return service.hold_or_release(name, "release")
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))

    @app.post("/api/campaigns/{name}/clean")
    def clean(name: str, body: CleanRequest):
        try:
            return service.clean_stage(name, stage=body.stage, jobs=body.jobs, and_retry=body.and_retry)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    if (web_dir / "css").exists():
        app.mount("/css", StaticFiles(directory=str(web_dir / "css")), name="css")
    if (web_dir / "js").exists():
        app.mount("/js", StaticFiles(directory=str(web_dir / "js")), name="js")

    @app.get("/")
    def index():
        return FileResponse(str(web_dir / "index.html"))

    return app
