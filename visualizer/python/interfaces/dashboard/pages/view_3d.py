"""Page 1: 3D Detector View (path='/', order=0, icon='box')."""

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html

from visualizer.interfaces.dashboard.components import kpi_card
from visualizer.interfaces.dashboard.figures_3d import build_3d_figure

dash.register_page(__name__, path="/", name="3D View", title="Visualização 3D do Detector", order=0, icon="box")


def layout():
    return html.Div(
        [
            dbc.Row(id="view3d-kpis"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            dcc.Graph(
                                id="graph-3d",
                                config={"displaylogo": False, "responsive": True},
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
                                    [html.I(className="bi bi-sliders me-2"), "Controles 3D"],
                                    className="fw-bold mb-3",
                                ),
                                dbc.Button(
                                    [html.I(className="bi bi-distribute-horizontal me-2"), "Alinhar Horizontal"],
                                    id="btn-3d-align",
                                    color="secondary",
                                    outline=True,
                                    size="sm",
                                    className="w-100 mb-3",
                                ),
                                html.Label("Abertura Wedge (Δφ°)", className="small fw-semibold"),
                                dcc.Slider(
                                    id="slider-3d-wedge",
                                    min=15,
                                    max=360,
                                    step=15,
                                    value=270,
                                    marks={90: "90°", 180: "180°", 270: "270°", 360: "360°"},
                                    className="mb-3",
                                ),
                                html.Label("Transparência (Opacidade)", className="small fw-semibold"),
                                dcc.Slider(
                                    id="slider-3d-opacity",
                                    min=0.05,
                                    max=1.0,
                                    step=0.05,
                                    value=0.65,
                                    marks={0.1: "10%", 0.5: "50%", 1.0: "100%"},
                                    className="mb-3",
                                ),
                                dbc.Switch(id="sw-3d-axial", label="Corte Axial (Z ≥ 0)", value=False, className="mb-2"),
                                dbc.Switch(id="sw-3d-grid", label="Grade (η, φ) 3D", value=False, className="mb-2"),
                                dbc.Switch(id="sw-3d-solenoid", label="Destacar Solenoide", value=True, className="mb-2"),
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
    Output("view3d-kpis", "children"),
    Output("graph-3d", "figure"),
    Input("store-geometry", "data"),
    Input("store-theme", "data"),
    Input("store-ui-theme", "data"),
    Input("slider-3d-wedge", "value"),
    Input("slider-3d-opacity", "value"),
    Input("sw-3d-axial", "value"),
    Input("sw-3d-grid", "value"),
    Input("sw-3d-solenoid", "value"),
    Input("btn-3d-align", "n_clicks"),
)
def _render_3d(geo, theme, ui_theme, wedge, opacity, axial, grid, solenoid, align_clicks):
    summary = (geo or {}).get("summary", {})
    kpis = [
        kpi_card("Volumes", str(summary.get("num_volumes", 0)), summary.get("file", ""), "layers", "primary"),
        kpi_card("Subsistemas", str(summary.get("num_groups", 0)), "Grupos ativos", "grid", "info"),
        kpi_card("Abertura", f"{wedge}°", "Corte Axial ON" if axial else "Completo em Z", "scissors", "warning"),
        kpi_card("Opacidade", f"{int(opacity * 100)}%", "Transparência 3D", "eye", "success"),
    ]
    fig = build_3d_figure(
        geo or {},
        theme or {},
        wedge_deg=wedge or 270,
        axial_cut=bool(axial),
        opacity=opacity or 0.65,
        show_grid=bool(grid),
        show_solenoid=bool(solenoid),
        horizontal=bool(align_clicks and align_clicks % 2 == 1),
        ui_theme=ui_theme or "light",
    )
    return kpis, fig
