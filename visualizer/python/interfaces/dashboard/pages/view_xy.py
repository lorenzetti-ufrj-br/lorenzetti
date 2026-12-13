"""Page 3: 2D Transverse (X-Y) Slice View (path='/xy', order=2)."""

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, callback, ctx, dcc, html

from visualizer.interfaces.dashboard.components import kpi_card
from visualizer.interfaces.dashboard.figures_2d import build_xy_figure

dash.register_page(
    __name__,
    path="/xy",
    name="2D X-Y",
    title="Corte Transversal (X-Y)",
    order=2,
    icon="bullseye",
)


def layout():
    return html.Div(
        [
            dbc.Row(id="viewxy-kpis"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            dcc.Graph(
                                id="graph-xy",
                                config={"displaylogo": False, "editable": True},
                            ),
                            className="geoview-card",
                        ),
                        lg=9,
                        className="mb-3",
                    ),
                    dbc.Col(
                        html.Div(
                            [
                                html.H6(
                                    [html.I(className="bi bi-sliders me-2"), "Fatia Longitudinal (Z)"],
                                    className="fw-bold mb-3",
                                ),
                                dcc.Slider(
                                    id="slider-xy-z",
                                    min=-6000,
                                    max=6000,
                                    step=100,
                                    value=0,
                                    marks={-4500: "-4.5m", 0: "0", 4500: "+4.5m"},
                                    className="mb-3",
                                ),
                                html.Div("Atalhos de Fatia", className="small fw-semibold mb-2"),
                                dbc.ButtonGroup(
                                    [
                                        dbc.Button("Barril", id="btn-xy-barrel", size="sm", outline=True, color="secondary"),
                                        dbc.Button("EMEC", id="btn-xy-emec", size="sm", outline=True, color="secondary"),
                                        dbc.Button("HEC", id="btn-xy-hec", size="sm", outline=True, color="secondary"),
                                        dbc.Button("FCAL", id="btn-xy-fcal", size="sm", outline=True, color="secondary"),
                                    ],
                                    className="w-100 mb-3",
                                ),
                                dbc.Switch(id="sw-xy-phi", label="Grade Azimutal (φ)", value=True, className="mb-2"),
                            ],
                            className="geoview-card",
                        ),
                        lg=3,
                        className="mb-3",
                    ),
                ]
            ),
        ]
    )


@callback(
    Output("slider-xy-z", "value"),
    Input("btn-xy-barrel", "n_clicks"),
    Input("btn-xy-emec", "n_clicks"),
    Input("btn-xy-hec", "n_clicks"),
    Input("btn-xy-fcal", "n_clicks"),
    prevent_initial_call=True,
)
def _preset_z(*_):
    mapping = {
        "btn-xy-barrel": 0,
        "btn-xy-emec": 3900,
        "btn-xy-hec": 4500,
        "btn-xy-fcal": 4900,
    }
    return mapping.get(ctx.triggered_id, 0)


@callback(
    Output("viewxy-kpis", "children"),
    Output("graph-xy", "figure"),
    Input("store-geometry", "data"),
    Input("store-theme", "data"),
    Input("store-ui-theme", "data"),
    Input("slider-xy-z", "value"),
    Input("sw-xy-phi", "value"),
)
def _render_xy(geo, theme, ui_theme, z_slice, phi_grid):
    z_val = float(z_slice or 0.0)
    vols = [
        v for v in (geo or {}).get("volumes", [])
        if float(v["zmin"]) <= z_val <= float(v["zmax"])
    ]
    rmax = max((float(v["rmax"]) for v in vols), default=0.0)
    kpis = [
        kpi_card("Posição Z", f"{z_val:.0f} mm", "Plano transversal", "bullseye", "primary"),
        kpi_card("Camadas na Fatia", str(len(vols)), "Volumes interceptados", "layers", "info"),
        kpi_card("Raio Externo", f"{rmax:.0f} mm", "Nesta fatia Z", "circle", "success"),
        kpi_card("Proporção", "1 : 1", "Escala isotrópica", "aspect-ratio", "warning"),
    ]
    fig = build_xy_figure(
        geo or {},
        theme or {},
        z_slice=z_val,
        show_phi_grid=bool(phi_grid),
        ui_theme=ui_theme or "light",
    )
    return kpis, fig
