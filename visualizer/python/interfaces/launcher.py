"""Single-process FastAPI + Three.js Web UI launcher and headless PDF/SVG exporter."""

from pathlib import Path
from typing import Optional

from visualizer.application import ExportService, GeometryService
from visualizer.domain.drawing import ExportRequest


def export_vector_pdf(
    geometry_path: str,
    output_path: str,
    view: str = "rz",
    fmt: str = "pdf",
    page_size: str = "a4_landscape",
) -> Path:
    """Headless vector export (PDF / SVG / PNG) without starting the web server."""
    geo_svc = GeometryService(geometry_path)
    exp_svc = ExportService()
    req = ExportRequest(view=view, fmt=fmt, page_size=page_size)
    data, _ = exp_svc.export_bytes(req, geo_svc.volumes(), geo_svc.detector_name)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return out


def launch_visualizer(
    geometry_path: Optional[str] = None,
    event_file: Optional[str] = None,
    host: str = "127.0.0.1",
    port: int = 8050,
    debug: bool = False,
    dev_theme: bool = False,
    theme_path: Optional[str] = None,
) -> None:
    """Starts the unified FastAPI server serving both REST /api/* and the Three.js Web UI."""
    import uvicorn
    from visualizer.interfaces.api.app import create_api_app

    app = create_api_app(
        geometry_path=geometry_path,
        event_file=event_file,
        dev_theme=dev_theme,
        theme_path=theme_path,
    )
    uvicorn.run(app, host=host, port=port, log_level="info" if debug else "warning")
