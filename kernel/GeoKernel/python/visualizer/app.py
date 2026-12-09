"""
app.py - Dash interactive application for Lorenzetti Detector Visualizer.
Provides hierarchical volume selection, spatial slice bars, interactive 2D technical cut,
and one-click publication-quality vector PDF export.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
import base64
import json
import os
from pathlib import Path

import dash
from dash import dcc, html, Input, Output, State, callback_context

try:
    from visualizer.models import TechnicalCutConfig, SliceConfig
    from visualizer.VectorPdfExporter import VectorPdfExporter
    from visualizer.api import find_canonical_geometry
except ImportError:
    from GeoKernel.visualizer.models import TechnicalCutConfig, SliceConfig
    from GeoKernel.visualizer.VectorPdfExporter import VectorPdfExporter
    from GeoKernel.visualizer.api import find_canonical_geometry


def create_dash_app(requests_pathname_prefix: str = "/") -> dash.Dash:
    """Builds and returns the configured Dash application instance."""
    app = dash.Dash(
        __name__,
        requests_pathname_prefix=requests_pathname_prefix,
        suppress_callback_exceptions=True,
        title="Lorenzetti Detector Visualizer",
    )

    default_geo = find_canonical_geometry("GALTIC")

    app.layout = html.Div(
        style={
            "fontFamily": "Segoe UI, -apple-system, BlinkMacSystemFont, Roboto, sans-serif",
            "backgroundColor": "#F4F6F9",
            "minHeight": "100vh",
            "margin": "0",
            "padding": "0",
            "color": "#212529",
        },
        children=[
            # 1. State Stores
            dcc.Store(id="store-current-geo-file", data=default_geo),
            dcc.Store(id="store-selected-layers", data=[]),
            dcc.Download(id="download-pdf-data"),

            # 2. Top Header / Navbar
            html.Header(
                style={
                    "backgroundColor": "#1A2530",
                    "color": "#FFFFFF",
                    "padding": "12px 24px",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "space-between",
                    "boxShadow": "0 2px 8px rgba(0,0,0,0.25)",
                },
                children=[
                    html.Div(
                        style={"display": "flex", "alignItems": "center", "gap": "12px"},
                        children=[
                            html.Span("🔬", style={"fontSize": "24px"}),
                            html.H1(
                                "Lorenzetti Detector Visualizer",
                                style={"fontSize": "20px", "fontWeight": "600", "margin": "0"},
                            ),
                            html.Span(
                                "v2.0",
                                style={
                                    "backgroundColor": "#00ADB5",
                                    "color": "#FFFFFF",
                                    "padding": "2px 8px",
                                    "borderRadius": "12px",
                                    "fontSize": "11px",
                                    "fontWeight": "bold",
                                },
                            ),
                        ],
                    ),
                    html.Div(
                        style={"display": "flex", "alignItems": "center", "gap": "16px"},
                        children=[
                            html.Label("Detector:", style={"fontWeight": "500", "color": "#EEEEEE"}),
                            dcc.Dropdown(
                                id="dropdown-detector",
                                options=[
                                    {"label": "GALTIC (Liquid Argon & TileCal)", "value": "GALTIC"},
                                    {"label": "ATLAS v2 (Declarative Canonical)", "value": "ATLAS"},
                                ],
                                value="GALTIC",
                                clearable=False,
                                style={"width": "260px", "color": "#222"},
                            ),
                            dcc.Upload(
                                id="upload-custom-json",
                                children=html.Button(
                                    "📁 Carregar JSON Custom",
                                    style={
                                        "backgroundColor": "#393E46",
                                        "color": "#EEEEEE",
                                        "border": "1px solid #555",
                                        "padding": "8px 14px",
                                        "borderRadius": "4px",
                                        "cursor": "pointer",
                                        "fontWeight": "500",
                                    },
                                ),
                                multiple=False,
                            ),
                            html.Button(
                                "📥 Exportar PDF Vetorial",
                                id="btn-header-export-pdf",
                                style={
                                    "backgroundColor": "#00ADB5",
                                    "color": "#FFFFFF",
                                    "border": "none",
                                    "padding": "8px 18px",
                                    "borderRadius": "4px",
                                    "cursor": "pointer",
                                    "fontWeight": "bold",
                                    "boxShadow": "0 2px 4px rgba(0,173,181,0.4)",
                                },
                            ),
                        ],
                    ),
                ],
            ),

            # 3. Main Workspace (Sidebar + Visualizer Canvas)
            html.Div(
                style={
                    "display": "flex",
                    "height": "calc(100vh - 65px)",
                    "overflow": "hidden",
                },
                children=[
                    # 3.1 Left Sidebar: Volume Hierarchy Tree & Slice Bars
                    html.Aside(
                        style={
                            "width": "360px",
                            "backgroundColor": "#FFFFFF",
                            "borderRight": "1px solid #DEE2E6",
                            "display": "flex",
                            "flexDirection": "column",
                            "overflowY": "auto",
                            "padding": "16px",
                            "boxShadow": "2px 0 6px rgba(0,0,0,0.03)",
                        },
                        children=[
                            # Volume Hierarchy Section
                            html.Div(
                                style={"marginBottom": "20px"},
                                children=[
                                    html.H3(
                                        "Hierarquia de Volumes",
                                        style={"fontSize": "15px", "fontWeight": "bold", "color": "#2B3A42", "margin": "0 0 10px 0"},
                                    ),
                                    html.P(
                                        "Selecione as camadas a incluir na visualização e corte:",
                                        style={"fontSize": "12px", "color": "#6C757D", "margin": "0 0 12px 0"},
                                    ),
                                    html.Div(
                                        id="tree-volume-container",
                                        style={"maxHeight": "240px", "overflowY": "auto", "border": "1px solid #E9ECEF", "borderRadius": "4px", "padding": "8px"},
                                        children=[
                                            dcc.Checklist(
                                                id="checklist-volumes",
                                                options=[],
                                                value=[],
                                                style={"fontSize": "13px", "lineHeight": "1.8"},
                                                inputStyle={"marginRight": "8px"},
                                            ),
                                        ],
                                    ),
                                ],
                            ),

                            # Slice Bars Section (Accordion / Retractable panel)
                            html.Details(
                                open=True,
                                style={
                                    "backgroundColor": "#F8F9FA",
                                    "border": "1px solid #E9ECEF",
                                    "borderRadius": "6px",
                                    "padding": "12px",
                                    "marginTop": "auto",
                                },
                                children=[
                                    html.Summary(
                                        "📐 Planos de Corte (Slice Bars)",
                                        style={"fontWeight": "bold", "fontSize": "14px", "cursor": "pointer", "outline": "none"},
                                    ),
                                    html.Div(
                                        style={"marginTop": "14px"},
                                        children=[
                                            html.Label("Corte Longitudinal Z [mm]:", style={"fontSize": "12px", "fontWeight": "600"}),
                                            dcc.RangeSlider(
                                                id="slider-slice-z",
                                                min=-6500,
                                                max=6500,
                                                step=100,
                                                value=[-6500, 6500],
                                                marks={-6500: "-6.5m", 0: "0", 6500: "+6.5m"},
                                                tooltip={"placement": "bottom", "always_visible": False},
                                            ),
                                            html.Label("Corte Radial R [mm]:", style={"fontSize": "12px", "fontWeight": "600", "marginTop": "8px", "display": "block"}),
                                            dcc.RangeSlider(
                                                id="slider-slice-r",
                                                min=0,
                                                max=4800,
                                                step=50,
                                                value=[0, 4800],
                                                marks={0: "0", 2000: "2.0m", 4800: "4.8m"},
                                                tooltip={"placement": "bottom", "always_visible": False},
                                            ),
                                            html.Label("Corte Angular Phi [°]:", style={"fontSize": "12px", "fontWeight": "600", "marginTop": "8px", "display": "block"}),
                                            dcc.RangeSlider(
                                                id="slider-slice-phi",
                                                min=0,
                                                max=360,
                                                step=15,
                                                value=[0, 360],
                                                marks={0: "0°", 90: "90°", 180: "180°", 270: "270°", 360: "360°"},
                                                tooltip={"placement": "bottom", "always_visible": False},
                                            ),
                                            html.Div(
                                                style={"display": "flex", "gap": "6px", "marginTop": "10px"},
                                                children=[
                                                    html.Button("90° Cut", id="btn-preset-90", n_clicks=0, style={"flex": "1", "fontSize": "11px", "padding": "4px"}),
                                                    html.Button("180° Cut", id="btn-preset-180", n_clicks=0, style={"flex": "1", "fontSize": "11px", "padding": "4px"}),
                                                    html.Button("Full 360°", id="btn-preset-360", n_clicks=0, style={"flex": "1", "fontSize": "11px", "padding": "4px"}),
                                                ],
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),

                    # 3.2 Right Main Canvas: Tabs for 3D & 2D Technical Cut
                    html.Main(
                        style={
                            "flex": "1",
                            "display": "flex",
                            "flexDirection": "column",
                            "backgroundColor": "#FFFFFF",
                            "overflowY": "auto",
                            "padding": "16px 24px",
                        },
                        children=[
                            dcc.Tabs(
                                id="tabs-view-mode",
                                value="tab-2d",
                                children=[
                                    dcc.Tab(
                                        label="📐 Corte Técnico 2D (Matplotlib com Cotas)",
                                        value="tab-2d",
                                        style={"fontWeight": "600", "padding": "10px 20px"},
                                        selected_style={"fontWeight": "bold", "color": "#00ADB5", "borderTop": "3px solid #00ADB5"},
                                    ),
                                    dcc.Tab(
                                        label="🌐 Vista 3D Interativa (WebGL)",
                                        value="tab-3d",
                                        style={"fontWeight": "600", "padding": "10px 20px"},
                                        selected_style={"fontWeight": "bold", "color": "#00ADB5", "borderTop": "3px solid #00ADB5"},
                                    ),
                                ],
                            ),

                            # Tab Content Container
                            html.Div(
                                id="tab-content",
                                style={"flex": "1", "marginTop": "16px", "display": "flex", "flexDirection": "column"},
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )

    # 4. Reactive Callbacks

    @app.callback(
        [Output("store-current-geo-file", "data"), Output("checklist-volumes", "options"), Output("checklist-volumes", "value")],
        [Input("dropdown-detector", "value"), Input("upload-custom-json", "contents")],
        [State("upload-custom-json", "filename")],
    )
    def update_geometry_file(detector_choice: str, upload_contents: Optional[str], upload_filename: Optional[str]) -> Tuple[str, List[Dict[str, str]], List[str]]:
        """Loads geometry file, registers volumes, and initializes checklist options."""
        ctx = callback_context
        triggered = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else "dropdown-detector"

        geo_path = find_canonical_geometry("GALTIC")
        if triggered == "upload-custom-json" and upload_contents:
            try:
                content_type, content_string = upload_contents.split(",")
                decoded = base64.b64decode(content_string).decode("utf-8")
                temp_path = f"/tmp/{upload_filename or 'custom_geometry.json'}"
                with open(temp_path, "w", encoding="utf-8") as f:
                    f.write(decoded)
                geo_path = temp_path
            except Exception:
                geo_path = find_canonical_geometry("GALTIC")
        elif detector_choice:
            geo_path = find_canonical_geometry(detector_choice)

        options: List[Dict[str, str]] = []
        default_selected: List[str] = []

        if geo_path and os.path.isfile(geo_path):
            with open(geo_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            volumes = data.get("volumes", [])
            for v in volumes:
                name = v.get("name", "Unknown")
                options.append({"label": name, "value": name})
                default_selected.append(name)

        return geo_path, options, default_selected

    @app.callback(
        Output("slider-slice-phi", "value"),
        [Input("btn-preset-90", "n_clicks"), Input("btn-preset-180", "n_clicks"), Input("btn-preset-360", "n_clicks")],
        prevent_initial_call=True,
    )
    def update_phi_presets(n90: int, n180: int, n360: int) -> List[int]:
        """Applies fast phi preset cuts."""
        ctx = callback_context
        btn_id = ctx.triggered[0]["prop_id"].split(".")[0] if ctx.triggered else ""
        if btn_id == "btn-preset-90":
            return [0, 90]
        elif btn_id == "btn-preset-180":
            return [0, 180]
        return [0, 360]

    @app.callback(
        Output("tab-content", "children"),
        [
            Input("tabs-view-mode", "value"),
            Input("store-current-geo-file", "data"),
            Input("checklist-volumes", "value"),
        ],
    )
    def render_tab_view(tab: str, geo_file: str, selected_volumes: List[str]) -> Any:
        """Switches between 2D Technical Cut and 3D WebGL Canvas."""
        if tab == "tab-3d":
            # 3D WebGL Three.js Canvas with axes
            return html.Div(
                style={"flex": "1", "display": "flex", "flexDirection": "column", "gap": "12px"},
                children=[
                    html.Div(
                        style={"display": "flex", "justifyContent": "space-between", "alignItems": "center"},
                        children=[
                            html.H3("Visualização 3D Volumétrica (WebGL)", style={"fontSize": "16px", "fontWeight": "bold", "margin": "0"}),
                            html.Span("Rotacione com o mouse • Zoom com scroll • Pan com botão direito", style={"fontSize": "12px", "color": "#666"}),
                        ],
                    ),
                    html.Iframe(
                        src="/index.html",
                        style={
                            "flex": "1",
                            "width": "100%",
                            "minHeight": "580px",
                            "border": "1px solid #DEE2E6",
                            "borderRadius": "6px",
                            "boxShadow": "0 2px 8px rgba(0,0,0,0.06)",
                        },
                    ),
                ],
            )

        # 2D Matplotlib Technical Cut
        return html.Div(
            style={"display": "flex", "flexDirection": "column", "gap": "14px"},
            children=[
                # Controls bar for 2D Technical Cut
                html.Div(
                    style={
                        "backgroundColor": "#F8F9FA",
                        "border": "1px solid #E9ECEF",
                        "borderRadius": "6px",
                        "padding": "12px 16px",
                        "display": "flex",
                        "alignItems": "center",
                        "justifyContent": "space-between",
                        "flexWrap": "wrap",
                        "gap": "16px",
                    },
                    children=[
                        html.Div(
                            style={"display": "flex", "alignItems": "center", "gap": "12px"},
                            children=[
                                html.Label("Corte:", style={"fontWeight": "600", "fontSize": "13px"}),
                                dcc.RadioItems(
                                    id="radio-cut-view",
                                    options=[
                                        {"label": " Longitudinal (R-Z)", "value": "rz"},
                                        {"label": " Transversal (R-Phi)", "value": "rphi"},
                                    ],
                                    value="rz",
                                    inline=True,
                                    style={"fontSize": "13px"},
                                    inputStyle={"marginRight": "4px", "marginLeft": "10px"},
                                ),
                            ],
                        ),
                        html.Div(
                            style={"display": "flex", "alignItems": "center", "gap": "16px"},
                            children=[
                                dcc.Checklist(
                                    id="check-show-cells",
                                    options=[{"label": " Limitação de Células (Grid)", "value": "cells"}],
                                    value=["cells"],
                                    inline=True,
                                    style={"fontSize": "13px"},
                                    inputStyle={"marginRight": "5px"},
                                ),
                                dcc.Checklist(
                                    id="check-show-dimensions",
                                    options=[{"label": " Cotas nas Pontas (R, Z)", "value": "dims"}],
                                    value=["dims"],
                                    inline=True,
                                    style={"fontSize": "13px"},
                                    inputStyle={"marginRight": "5px"},
                                ),
                                dcc.Checklist(
                                    id="check-symmetric-r",
                                    options=[{"label": " Simétrico ±R", "value": "sym"}],
                                    value=["sym"],
                                    inline=True,
                                    style={"fontSize": "13px"},
                                    inputStyle={"marginRight": "5px"},
                                ),
                                dcc.RadioItems(
                                    id="radio-dimension-unit",
                                    options=[{"label": " m", "value": "m"}, {"label": " mm", "value": "mm"}],
                                    value="m",
                                    inline=True,
                                    style={"fontSize": "13px"},
                                    inputStyle={"marginRight": "3px", "marginLeft": "6px"},
                                ),
                            ],
                        ),
                    ],
                ),

                # Technical Cut Canvas / Image
                html.Div(
                    style={
                        "backgroundColor": "#FFFFFF",
                        "border": "1px solid #DEE2E6",
                        "borderRadius": "6px",
                        "padding": "16px",
                        "textAlign": "center",
                        "boxShadow": "0 2px 6px rgba(0,0,0,0.04)",
                        "minHeight": "480px",
                        "display": "flex",
                        "alignItems": "center",
                        "justifyContent": "center",
                    },
                    children=[
                        html.Img(
                            id="img-technical-cut",
                            style={"maxWidth": "100%", "height": "auto", "borderRadius": "4px"},
                        ),
                    ],
                ),
            ],
        )

    @app.callback(
        Output("img-technical-cut", "src"),
        [
            Input("store-current-geo-file", "data"),
            Input("radio-cut-view", "value"),
            Input("check-show-cells", "value"),
            Input("check-show-dimensions", "value"),
            Input("check-symmetric-r", "value"),
            Input("radio-dimension-unit", "value"),
            Input("checklist-volumes", "value"),
        ],
    )
    def update_technical_cut_image(
        geo_file: str,
        view: str,
        show_cells_val: List[str],
        show_dims_val: List[str],
        sym_val: List[str],
        unit: str,
        selected_vols: List[str],
    ) -> str:
        """Generates real-time 2D technical cut preview via VectorPdfExporter."""
        if not geo_file or not os.path.isfile(geo_file):
            return ""

        cfg = TechnicalCutConfig(
            view="rz" if view == "rz" else "rphi",
            symmetric_r="sym" in (sym_val or []),
            show_cells="cells" in (show_cells_val or []),
            show_dimension_labels="dims" in (show_dims_val or []),
            dimension_unit="m" if unit == "m" else "mm",
            selected_layers=selected_vols,
            dpi=150,
            figsize=(14.0, 7.5),
        )

        exporter = VectorPdfExporter(geo_file)
        png_bytes = exporter.export_png_bytes(cfg)
        b64 = base64.b64encode(png_bytes).decode("utf-8")
        return f"data:image/png;base64,{b64}"

    @app.callback(
        Output("download-pdf-data", "data"),
        [Input("btn-header-export-pdf", "n_clicks")],
        [
            State("store-current-geo-file", "data"),
            State("radio-cut-view", "value"),
            State("check-show-cells", "value"),
            State("check-show-dimensions", "value"),
            State("check-symmetric-r", "value"),
            State("radio-dimension-unit", "value"),
            State("checklist-volumes", "value"),
        ],
        prevent_initial_call=True,
    )
    def download_vector_pdf(
        n_clicks: int,
        geo_file: str,
        view: Optional[str],
        show_cells_val: Optional[List[str]],
        show_dims_val: Optional[List[str]],
        sym_val: Optional[List[str]],
        unit: Optional[str],
        selected_vols: Optional[List[str]],
    ) -> Any:
        """Streams 100% vector PDF file for browser download."""
        if not n_clicks or not geo_file or not os.path.isfile(geo_file):
            return dash.no_update

        v = view or "rz"
        cfg = TechnicalCutConfig(
            view="rz" if v == "rz" else "rphi",
            symmetric_r="sym" in (sym_val or []),
            show_cells="cells" in (show_cells_val or []),
            show_dimension_labels="dims" in (show_dims_val or []),
            dimension_unit="m" if unit == "m" else "mm",
            selected_layers=selected_vols,
            dpi=300,
            figsize=(16.0, 9.0),
        )

        exporter = VectorPdfExporter(geo_file)
        pdf_bytes = exporter.export_pdf_bytes(cfg)
        filename = f"lorenzetti_{v.upper()}_technical_cut.pdf"
        return dcc.send_bytes(pdf_bytes, filename)

    return app
