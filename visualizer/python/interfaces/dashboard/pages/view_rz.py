"""Page 2: 2D Longitudinal (R-Z) View with draggable/editable annotations (path='/rz', order=1)."""

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, callback, dcc, html

from visualizer.interfaces.dashboard.components import kpi_card
from visualizer.interfaces.dashboard.figures_2d import build_rz_figure

dash.register_page(
    __name__,
    path="/rz",
    name="2D R-Z",
    title="Corte Longitudinal (R-Z)",
    order=1,
    icon="arrows-expand",
)


def layout():
    return html.Div(
        [
            dbc.Row(id="viewrz-kpis"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            dcc.Graph(
                                id="graph-rz",
                                config={
                                    "displaylogo": False,
                                    "editable": True,
                                    "edits": {
                                        "annotationPosition": True,
                                        "annotationText": True,
                                        "annotationTail": True,
                                    },
                                },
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
                                    [html.I(className="bi bi-sliders me-2"), "Opções R-Z"],
                                    className="fw-bold mb-3",
                                ),
                                html.Label("Simetria", className="small fw-semibold"),
                                dbc.Select(
                                    id="sel-rz-symmetry",
                                    options=[
                                        {"label": "Quadrante (+R, +Z)", "value": "quadrant"},
                                        {"label": "Metade Superior (+R, ±Z)", "value": "upper_half"},
                                        {"label": "Completo (±R, ±Z)", "value": "full"},
                                    ],
                                    value="upper_half",
                                    size="sm",
                                    className="mb-3",
                                ),
                                dbc.Switch(id="sw-rz-grid", label="Grade de Células", value=True, className="mb-2"),
                                dbc.Switch(id="sw-rz-eta", label="Raios de η", value=True, className="mb-2"),
                                dbc.Switch(id="sw-rz-solenoid", label="Destacar Solenoide", value=True, className="mb-2"),
                                dbc.Switch(id="sw-rz-dims", label="Cotas (R_max, L_Z)", value=True, className="mb-3"),
                                html.Hr(),
                                html.Div(
                                    "Dica: arraste qualquer texto diretamente no gráfico ou clique para editar inline.",
                                    className="small text-muted",
                                ),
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
    Output("viewrz-kpis", "children"),
    Output("graph-rz", "figure"),
    Input("store-geometry", "data"),
    Input("store-theme", "data"),
    Input("store-ui-theme", "data"),
    Input("sel-rz-symmetry", "value"),
    Input("sw-rz-grid", "value"),
    Input("sw-rz-eta", "value"),
    Input("sw-rz-solenoid", "value"),
    Input("sw-rz-dims", "value"),
)
def _render_rz(geo, theme, ui_theme, symmetry, grid, eta_rays, solenoid, dims):
    summary = (geo or {}).get("summary", {})
    kpis = [
        kpi_card("Volumes", str(summary.get("num_volumes", 0)), "No corte R-Z", "layers", "primary"),
        kpi_card("R_max", f"{summary.get('rmax_mm', 0):.0f} mm", "Raio externo", "arrows-vertical", "info"),
        kpi_card("L_Z", f"{summary.get('lz_mm', 0):.0f} mm", "Comprimento total", "arrows-expand-vertical", "success"),
        kpi_card("Subsistemas", str(summary.get("num_groups", 0)), "Grupos", "grid", "warning"),
    ]
    fig = build_rz_figure(
        geo or {},
        theme or {},
        symmetry=symmetry or "upper_half",
        show_grid=bool(grid),
        show_eta_rays=bool(eta_rays),
        show_solenoid=bool(solenoid),
        show_dimensions=bool(dims),
        ui_theme=ui_theme or "light",
    )
    return kpis, fig
