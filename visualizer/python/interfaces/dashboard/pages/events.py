"""Page 5: HIT / ESD Event Display Inspector (path='/events', order=4, icon='activity')."""

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, html

from visualizer.interfaces.dashboard.app import get_api
from visualizer.interfaces.dashboard.components import empty_state, kpi_card

dash.register_page(
    __name__,
    path="/events",
    name="Eventos HIT/ESD",
    title="Inspeção de Eventos HIT / ESD",
    order=4,
    icon="activity",
)


def layout():
    return html.Div(
        [
            html.Div(
                dbc.Row(
                    [
                        dbc.Col(
                            dbc.Input(
                                id="inp-event-path",
                                placeholder="Caminho para arquivo .root (HIT ou ESD)...",
                                size="sm",
                            ),
                            md=8,
                        ),
                        dbc.Col(
                            dbc.Button(
                                [html.I(className="bi bi-folder2-open me-2"), "Carregar ROOT"],
                                id="btn-load-event",
                                color="primary",
                                size="sm",
                                className="w-100",
                            ),
                            md=4,
                        ),
                    ],
                    className="g-2",
                ),
                className="geoview-card mb-3",
            ),
            html.Div(id="events-body"),
        ]
    )


@callback(
    Output("events-body", "children"),
    Input("btn-load-event", "n_clicks"),
    Input("store-event", "data"),
    State("inp-event-path", "value"),
)
def _render_events(n_clicks, evt_state, filepath):
    api = get_api()
    if n_clicks and filepath:
        api.load_event_file(filepath)

    info = api.events_info()
    if not info.get("loaded"):
        return empty_state(
            "activity",
            "Nenhum arquivo HIT/ESD carregado",
            "Inicie com `geoview.py -i geo.json -e Zee.ESD.root` ou informe o caminho acima.",
        )

    idx = int((evt_state or {}).get("event_idx", 0))
    min_e = float((evt_state or {}).get("min_energy_mev", 50.0))
    payload = api.get_event(idx, min_energy_mev=min_e)
    cells = sorted(payload.get("cells", []), key=lambda c: c["energy"], reverse=True)[:15]

    rows = [
        html.Tr(
            [
                html.Td(c["layer"]),
                html.Td(f"{c['eta']:.3f}"),
                html.Td(f"{c['phi']:.3f}"),
                html.Td(f"{c['energy']:.1f}"),
            ]
        )
        for c in cells
    ]
    return html.Div(
        [
            dbc.Row(
                [
                    kpi_card("Evento", f"{idx} / {info.get('total_events', 0)}", info.get("source_type", ""), "hash", "primary"),
                    kpi_card("Células Ativas", str(len(payload.get("cells", []))), f"E > {min_e:.0f} MeV", "grid-3x3", "info"),
                    kpi_card("Energia Total", f"{payload.get('total_energy_gev', 0):.2f} GeV", "Soma das células", "lightning", "success"),
                    kpi_card("Seeds", str(len(payload.get("seeds", []))), "Partículas/RoIs", "bullseye", "warning"),
                ]
            ),
            html.Div(
                [
                    html.H6("Top 15 Células mais Energéticas", className="fw-bold mb-2"),
                    dbc.Table(
                        [
                            html.Thead(html.Tr([html.Th("Layer"), html.Th("η"), html.Th("φ"), html.Th("E [MeV]")])),
                            html.Tbody(rows),
                        ],
                        striped=True,
                        hover=True,
                        size="sm",
                        className="mb-0",
                    ),
                ],
                className="geoview-card",
            ),
        ]
    )
