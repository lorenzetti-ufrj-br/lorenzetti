"""Page 6: Vector PDF / SVG / PNG Export Center (path='/export', order=5)."""

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html

from visualizer.interfaces.dashboard.app import get_api
from visualizer.interfaces.dashboard.components import alert

dash.register_page(
    __name__,
    path="/export",
    name="Exportar PDF",
    title="Central de Exportação Vetorial (PDF / SVG / PNG)",
    order=5,
    icon="file-earmark-pdf",
)


def layout():
    return html.Div(
        [
            dcc.Download(id="download-export-file"),
            dbc.Row(
                [
                    dbc.Col(
                        html.Div(
                            [
                                html.H6(
                                    [html.I(className="bi bi-printer me-2"), "Configurações de Exportação"],
                                    className="fw-bold mb-3",
                                ),
                                html.Label("Vista", className="small fw-semibold"),
                                dbc.Select(
                                    id="exp-view",
                                    options=[
                                        {"label": "2D Longitudinal (R-Z)", "value": "rz"},
                                        {"label": "2D Transversal (X-Y)", "value": "xy"},
                                        {"label": "3D (Câmera Atual)", "value": "3d"},
                                        {"label": "Relatório Completo (3 páginas: R-Z + X-Y + 3D)", "value": "report"},
                                    ],
                                    value="rz",
                                    size="sm",
                                    className="mb-3",
                                ),
                                html.Label("Formato", className="small fw-semibold"),
                                dbc.Select(
                                    id="exp-fmt",
                                    options=[
                                        {"label": "PDF Vetorial (LaTeX)", "value": "pdf"},
                                        {"label": "SVG Vetorial", "value": "svg"},
                                        {"label": "PNG (600 DPI)", "value": "png"},
                                    ],
                                    value="pdf",
                                    size="sm",
                                    className="mb-3",
                                ),
                                html.Label("Tamanho da Página", className="small fw-semibold"),
                                dbc.Select(
                                    id="exp-page",
                                    options=[
                                        {"label": "A4 Paisagem", "value": "a4_landscape"},
                                        {"label": "A4 Retrato", "value": "a4_portrait"},
                                        {"label": "Slide 16:9", "value": "slide_16_9"},
                                        {"label": "Coluna de Artigo", "value": "article_col"},
                                    ],
                                    value="a4_landscape",
                                    size="sm",
                                    className="mb-3",
                                ),
                                html.Label("Título Customizado (opcional)", className="small fw-semibold"),
                                dbc.Input(id="exp-title", placeholder="Ex.: GALTIC v1 — Corte R-Z", size="sm", className="mb-3"),
                                dbc.Switch(id="exp-transparent", label="Fundo Transparente", value=False, className="mb-2"),
                                dbc.Switch(id="exp-legend", label="Incluir Legenda", value=True, className="mb-2"),
                                dbc.Switch(id="exp-dims", label="Incluir Cotas LaTeX (R_max, L_Z)", value=True, className="mb-3"),
                                dbc.Button(
                                    [html.I(className="bi bi-download me-2"), "Gerar e Baixar Arquivo"],
                                    id="btn-run-export",
                                    color="primary",
                                    className="w-100",
                                ),
                            ],
                            className="geoview-card",
                        ),
                        md=6,
                        className="mb-3",
                    ),
                    dbc.Col(
                        html.Div(
                            [
                                html.H6(
                                    [html.I(className="bi bi-info-circle me-2"), "Resumo & Status"],
                                    className="fw-bold mb-3",
                                ),
                                html.Div(id="exp-status"),
                            ],
                            className="geoview-card h-100",
                        ),
                        md=6,
                        className="mb-3",
                    ),
                ]
            ),
        ]
    )


@callback(
    Output("download-export-file", "data"),
    Output("exp-status", "children"),
    Input("btn-run-export", "n_clicks"),
    State("exp-view", "value"),
    State("exp-fmt", "value"),
    State("exp-page", "value"),
    State("exp-title", "value"),
    State("exp-transparent", "value"),
    State("exp-legend", "value"),
    State("exp-dims", "value"),
    State("store-theme", "data"),
    State("store-drawing", "data"),
    State("store-geometry", "data"),
    prevent_initial_call=True,
)
def _do_export(_, view, fmt, page_size, title, transparent, legend, dims, theme, drawing, geo):
    api = get_api()
    payload = {
        "view": view,
        "fmt": fmt,
        "page_size": page_size,
        "title": title or None,
        "transparent_bg": bool(transparent),
        "show_legend": bool(legend),
        "show_dimensions": bool(dims),
        "theme": theme or {},
        "drawing": drawing or {},
    }
    raw, _ = api.export_figure(payload)
    det = (geo or {}).get("summary", {}).get("detector", "detector")
    ext = "pdf" if (view == "report" and fmt == "pdf") else fmt
    fname = f"{det}_{view}.{ext}"
    return (
        dcc.send_bytes(raw, filename=fname),
        alert("success", f"Arquivo '{fname}' gerado com sucesso ({len(raw) / 1024:.1f} KB).", title="Exportação concluída"),
    )
