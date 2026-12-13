"""Dash 3 Multipage app factory (geoview-shell: sidebar, topbar, theme toggle, shared stores)."""

from pathlib import Path
from typing import Optional

import dash
import dash_bootstrap_components as dbc
from dash import Dash, Input, Output, State, dcc, html

from visualizer.domain.drawing import ColorTheme, DrawingConfig
from visualizer.interfaces.dashboard.api_client import GeoViewApi
from visualizer.interfaces.dashboard.components import status_badge

HERE = Path(__file__).parent
_API_CLIENT: Optional[GeoViewApi] = None


def get_api() -> GeoViewApi:
    """Returns the active GeoViewApi client bound to the Dash application."""
    if _API_CLIENT is None:
        raise RuntimeError("GeoViewApi is not initialized. Call create_dash_app(api) first.")
    return _API_CLIENT


def _sidebar() -> html.Div:
    links = [
        dbc.NavLink(
            [html.I(className=f"bi bi-{page.get('icon', 'circle')}"), html.Span(page["name"])],
            href=page["relative_path"],
            active="exact" if page["path"] == "/" else "partial",
            className="sidebar-link",
        )
        for page in sorted(dash.page_registry.values(), key=lambda p: p.get("order", 0))
    ]
    return html.Div(
        [
            html.Div("GEOVIEW", className="sidebar-logo"),
            html.Div("LORENZETTI", className="sidebar-subtitle"),
            dbc.Nav(links, vertical=True, className="flex-column"),
            html.Div(
                dbc.Button(
                    [html.I(className="bi bi-download me-2"), "PDF Rápido"],
                    id="btn-quick-pdf",
                    color="primary",
                    size="sm",
                    className="w-100",
                ),
                className="sidebar-footer",
            ),
        ],
        className="geoview-sidebar",
    )


def _topbar(detector_label: str) -> html.Div:
    return html.Div(
        [
            html.Div("Lorenzetti GeoView", id="topbar-title", className="geoview-topbar-title"),
            html.Div(
                [
                    status_badge("healthy", detector_label, icon="cpu"),
                    html.Span(id="topbar-event-badge"),
                    html.Span("v1.0", className="geoview-version"),
                    html.Button(
                        html.I(id="theme-icon", className="bi bi-moon"),
                        id="theme-button",
                        className="bt-theme-mode",
                        title="Alternar tema Claro / Escuro",
                        n_clicks=0,
                    ),
                ],
                className="geoview-topbar-actions",
            ),
        ],
        className="geoview-topbar",
    )


def create_dash_app(api: GeoViewApi) -> Dash:
    """Creates and configures the Dash 3 multipage application with sidebar, topbar, and stores."""
    global _API_CLIENT
    _API_CLIENT = api

    geo_data = api.get_geometry()
    summary = geo_data.get("summary", {})
    detector_label = f"{summary.get('detector', 'Detector')} v{summary.get('version', '1')}"

    app = Dash(
        __name__,
        use_pages=True,
        pages_folder=str(HERE / "pages"),
        assets_folder=str(HERE / "assets"),
        external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.BOOTSTRAP],
        suppress_callback_exceptions=True,
        title="Lorenzetti GeoView",
    )

    app.layout = html.Div(
        [
            dcc.Location(id="url"),
            dcc.Store(id="store-geometry", data=geo_data),
            dcc.Store(id="store-theme", data=ColorTheme().model_dump()),
            dcc.Store(id="store-drawing", data=DrawingConfig().model_dump()),
            dcc.Store(id="store-event", data={"event_idx": 0, "min_energy_mev": 50.0, "scale": "log"}),
            dcc.Store(id="store-ui-theme", data="light"),
            dcc.Download(id="download-quick-pdf"),
            _sidebar(),
            _topbar(detector_label),
            html.Main(dash.page_container, className="geoview-content"),
        ],
        id="geoview-root",
    )

    @app.callback(Output("topbar-title", "children"), Input("url", "pathname"))
    def _update_title(pathname: str):
        for page in dash.page_registry.values():
            if page["path"] == pathname:
                return page.get("title", page["name"])
        return "Lorenzetti GeoView"

    @app.callback(
        Output("download-quick-pdf", "data"),
        Input("btn-quick-pdf", "n_clicks"),
        State("store-theme", "data"),
        State("store-drawing", "data"),
        prevent_initial_call=True,
    )
    def _quick_pdf(_, theme_data, drawing_data):
        payload = {
            "view": "rz",
            "fmt": "pdf",
            "theme": theme_data or {},
            "drawing": drawing_data or {},
        }
        raw, _ = api.export_figure(payload)
        return dcc.send_bytes(raw, filename=f"{summary.get('detector', 'detector')}_rz.pdf")

    app.clientside_callback(
        """
        function(n_clicks, current) {
            const next = (n_clicks && current === "light") ? "dark" : "light";
            document.documentElement.setAttribute("data-bs-theme", next);
            return [next, next === "dark" ? "bi bi-sun" : "bi bi-moon"];
        }
        """,
        Output("store-ui-theme", "data"),
        Output("theme-icon", "className"),
        Input("theme-button", "n_clicks"),
        State("store-ui-theme", "data"),
        prevent_initial_call=True,
    )

    return app
