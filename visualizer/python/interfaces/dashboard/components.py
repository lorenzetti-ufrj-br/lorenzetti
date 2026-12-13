"""Reusable UI components following moda-hub's visual language (Bootstrap Icons + CSS tokens)."""

from typing import Any
import dash_bootstrap_components as dbc
from dash import html


def status_badge(modifier: str, label: str, icon: str = "") -> html.Span:
    """Status pill badge: modifier in {healthy, warning, critical, neutral}."""
    children = [html.I(className=f"bi bi-{icon}"), label] if icon else [label]
    return html.Span(children, className=f"sensor-badge sensor-badge-{modifier}")


def alert(kind: str, children: Any, *, title: str = "") -> html.Div:
    """Inline alert banner: kind in {success, warning, danger, info}."""
    body = [html.Div(title, className="fw-bold mb-1"), children] if title else children
    return html.Div(body, className=f"moda-alert moda-alert-{kind}")


def empty_state(icon: str, title: str, subtitle: str = "") -> html.Div:
    """Clean empty state placeholder."""
    return html.Div(
        [
            html.I(className=f"bi bi-{icon} empty-state-icon"),
            html.Div(title, className="empty-state-title"),
            html.Div(subtitle, className="empty-state-subtitle") if subtitle else None,
        ],
        className="empty-state geoview-card",
    )


def kpi_card(title: str, value: str, subtitle: str, icon: str, accent: str = "secondary") -> dbc.Col:
    """Top-level KPI summary card matching moda-hub's metric cards."""
    return dbc.Col(
        html.Div(
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(title, className="metric-title"),
                            html.Div(value, className="metric-value"),
                            html.Div(subtitle, className="metric-subtitle"),
                        ]
                    ),
                    html.I(
                        className=f"bi bi-{icon} fs-2 text-{accent}",
                        style={"opacity": "0.85"},
                    ),
                ],
                className="d-flex justify-content-between align-items-center",
            ),
            className="geoview-card h-100",
        ),
        md=3,
        sm=6,
        className="mb-3",
    )
