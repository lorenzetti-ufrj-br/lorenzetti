"""Page 4: Colors & Modules Manager (path='/colors', order=3, icon='palette')."""

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, html

from visualizer.domain.palettes import COLOR_PRESETS, get_preset_colors
from visualizer.interfaces.dashboard.components import status_badge

dash.register_page(
    __name__,
    path="/colors",
    name="Cores & Módulos",
    title="Paletas, Cores e Visibilidade dos Módulos",
    order=3,
    icon="palette",
)


def layout():
    return html.Div(
        [
            html.Div(
                [
                    html.Div("Presets de Paleta", className="fw-bold mb-2"),
                    dbc.ButtonGroup(
                        [
                            dbc.Button("ATLAS Classic", id="preset-atlas_classic", size="sm", color="primary", outline=True),
                            dbc.Button("Paper Clean", id="preset-paper_clean", size="sm", color="primary", outline=True),
                            dbc.Button("Grayscale (P&B)", id="preset-grayscale", size="sm", color="primary", outline=True),
                            dbc.Button("Dark Contrast", id="preset-dark", size="sm", color="primary", outline=True),
                        ],
                        className="me-3",
                    ),
                ],
                className="geoview-card mb-3",
            ),
            dbc.Row(id="colors-group-cards"),
        ]
    )


@callback(
    Output("store-theme", "data"),
    Input("preset-atlas_classic", "n_clicks"),
    Input("preset-paper_clean", "n_clicks"),
    Input("preset-grayscale", "n_clicks"),
    Input("preset-dark", "n_clicks"),
    Input({"type": "group-color", "group": ALL}, "value"),
    Input({"type": "group-visible", "group": ALL}, "value"),
    State("store-theme", "data"),
    prevent_initial_call=True,
)
def _update_theme(n1, n2, n3, n4, group_colors, group_visible, current_theme):
    theme = dict(current_theme or {})
    tid = ctx.triggered_id
    if isinstance(tid, str) and tid.startswith("preset-"):
        preset_name = tid.replace("preset-", "")
        theme["preset"] = preset_name
        theme["group_colors"] = get_preset_colors(preset_name)
        return theme

    if isinstance(tid, dict):
        group_name = tid["group"]
        if tid["type"] == "group-color":
            gc = dict(theme.get("group_colors") or {})
            for idx, item in enumerate(ctx.inputs_list[4]):
                if item["id"]["group"] == group_name:
                    gc[group_name] = group_colors[idx]
            theme["group_colors"] = gc
        elif tid["type"] == "group-visible":
            hidden = set(theme.get("hidden_groups") or [])
            for idx, item in enumerate(ctx.inputs_list[5]):
                if item["id"]["group"] == group_name:
                    if group_visible[idx]:
                        hidden.discard(group_name)
                    else:
                        hidden.add(group_name)
            theme["hidden_groups"] = sorted(hidden)
    return theme


@callback(
    Output("colors-group-cards", "children"),
    Input("store-geometry", "data"),
    Input("store-theme", "data"),
)
def _render_cards(geo, theme):
    groups = (geo or {}).get("groups", [])
    preset = get_preset_colors((theme or {}).get("preset", "atlas_classic"))
    gc = (theme or {}).get("group_colors") or {}
    hidden = set((theme or {}).get("hidden_groups") or [])

    cards = []
    for g in groups:
        name = g["name"]
        color = gc.get(name, preset.get(name, g["color"]))
        visible = name not in hidden
        cards.append(
            dbc.Col(
                html.Div(
                    [
                        html.Div(
                            [
                                html.Div(
                                    [
                                        status_badge("healthy" if visible else "warning", name),
                                        html.Span(f" ({len(g['volumes'])} vols)", className="small text-muted ms-1"),
                                    ]
                                ),
                                html.Div(
                                    [
                                        dbc.Input(
                                            type="color",
                                            id={"type": "group-color", "group": name},
                                            value=color,
                                            style={"width": "42px", "height": "30px", "padding": "2px"},
                                            className="me-2",
                                        ),
                                        dbc.Switch(
                                            id={"type": "group-visible", "group": name},
                                            value=visible,
                                            label="Visível",
                                        ),
                                    ],
                                    className="d-flex align-items-center",
                                ),
                            ],
                            className="d-flex justify-content-between align-items-center mb-2",
                        ),
                        html.Div(
                            ", ".join(g["volumes"][:8]) + (" ..." if len(g["volumes"]) > 8 else ""),
                            className="small text-muted",
                        ),
                    ],
                    className="geoview-card h-100",
                ),
                md=6,
                className="mb-3",
            )
        )
    return cards
