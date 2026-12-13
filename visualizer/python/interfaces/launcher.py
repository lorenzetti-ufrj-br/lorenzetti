"""Server launcher combining FastAPI backend and Dash 3 Multipage Dashboard."""

from pathlib import Path
from typing import Optional
import threading
import time

from visualizer.application import ExportService, GeometryService
from visualizer.domain.drawing import ExportRequest


def export_vector_pdf(
    geometry_path: str,
    output_path: str,
    view: str = "rz",
    fmt: str = "pdf",
    page_size: str = "a4_landscape",
) -> Path:
    """Headless vector export (PDF / SVG / PNG) without starting web servers."""
    geo_svc = GeometryService(geometry_path)
    exp_svc = ExportService()
    req = ExportRequest(view=view, fmt=fmt, page_size=page_size)
    data, _ = exp_svc.export_bytes(req, geo_svc.volumes(), geo_svc.detector_name)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


def launch_visualizer(
    geometry_path: str,
    event_file: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 8050,
    api_port: int = 8051,
    debug: bool = False,
) -> None:
    """Starts FastAPI on api_port and Dash 3 Multipage Dashboard on port."""
    import uvicorn
    from visualizer.interfaces.api.app import create_api_app
    from visualizer.interfaces.dashboard.api_client import GeoViewApi
    from visualizer.interfaces.dashboard.app import create_dash_app

    api_app = create_api_app(geometry_path=geometry_path, event_file=event_file)
    config = uvicorn.Config(api_app, host=host, port=api_port, log_level="warning")
    server = uvicorn.Server(config)

    api_thread = threading.Thread(target=server.run, daemon=True)
    api_thread.start()
    time.sleep(0.6)

    api_client = GeoViewApi(f"http://{host}:{api_port}")
    dash_app = create_dash_app(api_client)
    dash_app.run(host=host, port=port, debug=debug)
