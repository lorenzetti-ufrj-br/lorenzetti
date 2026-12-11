"""
server.py - FastAPI + Uvicorn server (with Dash mount and automatic zero-dependency
http.server fallback when uvicorn/fastapi are not installed in the container).
"""

from typing import Any, Optional
import http.server
import io
import json
import os
import socketserver
import urllib.parse
import webbrowser

from visualizer.core.event_loader import EventLoader
from visualizer.core.geometry_loader import load_geometry
from visualizer.core.models import DrawingConfig
from visualizer.exporter.pdf_exporter import VectorPdfExporter
from visualizer.viewer.scene_2d import build_default_2d_config
from visualizer.viewer.scene_3d import build_3d_scene_payload

_DEFAULT_WEB_DIR = next(
    (
        d
        for d in [
            os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../../../web")),
            os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../../web")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../web")),
        ]
        if os.path.isdir(d)
    ),
    os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../../../web")),
)


class _FallbackHttpHandler(http.server.SimpleHTTPRequestHandler):
    """Zero-dependency HTTP handler mirroring all FastAPI /api/* routes + static web/."""

    geometry_file: str = ""
    event_loader: Optional[EventLoader] = None
    web_dir: str = _DEFAULT_WEB_DIR

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=self.web_dir, **kwargs)

    def _send_json(self, data: Any, status: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json({"status": "ok", "geometry_file": self.geometry_file})
        elif path == "/api/geometry":
            geom = load_geometry(self.geometry_file)
            self._send_json(build_3d_scene_payload(geom))
        elif path == "/api/scene/2d":
            view = params.get("view", ["rz"])[0]
            z_slice = float(params.get("z_slice_mm", ["0.0"])[0])
            geom = load_geometry(self.geometry_file)
            cfg = build_default_2d_config(geom, view="xy" if view == "xy" else "rz", z_slice_mm=z_slice)
            self._send_json(cfg.model_dump())
        elif path == "/api/event/info":
            if self.event_loader is None:
                self._send_json({"loaded": False, "n_events": 0, "tier": "NONE", "filename": ""})
            else:
                info = self.event_loader.info()
                info["loaded"] = True
                self._send_json(info)
        elif path == "/api/event":
            idx = int(params.get("idx", ["0"])[0])
            min_e = float(params.get("min_e", ["50.0"])[0])
            if self.event_loader is None:
                self._send_json({"event": 0, "n_events": 0, "tier": "NONE", "cells": [], "seeds": [], "max_e": 0.0})
            else:
                self._send_json(self.event_loader.get_event(idx=idx, min_energy_mev=min_e))
        elif path == "/api/layout/load":
            lpath = params.get("path", [""])[0]
            if not lpath or not os.path.isfile(lpath):
                self._send_json({"detail": f"Layout file not found: {lpath}"}, status=404)
                return
            with open(lpath, "r", encoding="utf-8") as f:
                self._send_json(DrawingConfig.model_validate(json.load(f)).model_dump())
        else:
            super().do_GET()

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        payload = json.loads(raw.decode("utf-8"))

        if parsed.path == "/api/export_pdf":
            cfg = DrawingConfig.model_validate(payload)
            geom = load_geometry(self.geometry_file)
            event_data = None
            if self.event_loader is not None and cfg.event_index is not None:
                event_data = self.event_loader.get_event(idx=cfg.event_index, min_energy_mev=cfg.min_energy_mev)
            exporter = VectorPdfExporter(geom)
            buf = io.BytesIO()
            exporter.export(cfg, buf, event_data=event_data)
            content = buf.getvalue()
            media = {"pdf": "application/pdf", "svg": "image/svg+xml", "png": "image/png"}.get(
                cfg.output_format, "application/pdf"
            )
            det_name = geom.get("metadata", {}).get("detector", "detector").lower()
            self.send_response(200)
            self.send_header("Content-Type", media)
            self.send_header("Content-Disposition", f'attachment; filename="{det_name}_{cfg.view}.{cfg.output_format}"')
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        elif parsed.path == "/api/layout/save":
            filepath = str(payload.get("filepath", "")).strip()
            cfg = DrawingConfig.model_validate(payload.get("config", {}))
            os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(cfg.model_dump(), f, indent=2)
            self._send_json({"status": "ok", "path": filepath})
        else:
            self._send_json({"detail": "Not found"}, status=404)


def create_app(
    geometry_file: str,
    web_dir: Optional[str] = None,
    event_file: Optional[str] = None,
) -> Any:
    """Builds the FastAPI application mounting REST API, optional Dash app, and static web/."""
    from fastapi import FastAPI
    from fastapi.staticfiles import StaticFiles
    from visualizer.web_app.api import create_api_router
    from visualizer.web_app.dash_app import create_dash_app

    app = FastAPI(title="Lorenzetti GeoView", version="2.0.0")
    app.include_router(create_api_router(geometry_file, event_file=event_file))

    dash_app = create_dash_app(geometry_file)
    if dash_app is not None:
        try:
            from starlette.middleware.wsgi import WSGIMiddleware

            app.mount("/dash", WSGIMiddleware(dash_app.server))
        except ImportError:
            pass

    static_dir = web_dir or _DEFAULT_WEB_DIR
    if os.path.isdir(static_dir):
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


def launch_visualizer(
    geometry_file: str,
    port: int = 8080,
    host: str = "127.0.0.1",
    open_browser: bool = True,
    event_file: Optional[str] = None,
) -> None:
    """Starts the visualizer server (FastAPI+Uvicorn when available, else stdlib http.server)."""
    url = f"http://{host}:{port}"
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        import uvicorn

        app = create_app(geometry_file, event_file=event_file)
        uvicorn.run(app, host=host, port=port, log_level="info")
    except ImportError:
        ev_loader = EventLoader(event_file) if event_file else None
        handler_cls = type(
            "GeoViewHandler",
            (_FallbackHttpHandler,),
            {
                "geometry_file": os.path.abspath(geometry_file),
                "event_loader": ev_loader,
                "web_dir": _DEFAULT_WEB_DIR,
            },
        )
        socketserver.TCPServer.allow_reuse_address = True
        print(f"Lorenzetti GeoView (stdlib HTTP fallback) serving {geometry_file} at {url}")
        print("Press Ctrl+C to stop.")
        with socketserver.TCPServer((host, port), handler_cls) as httpd:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nGeoView server stopped.")
