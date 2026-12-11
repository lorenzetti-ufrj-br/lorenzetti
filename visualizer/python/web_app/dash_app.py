"""
dash_app.py - Optional Dash companion app mounted at /dash inside FastAPI.
"""

from typing import Any, Optional


def create_dash_app(geometry_file: str, requests_pathname_prefix: str = "/dash/") -> Optional[Any]:
    """Creates a Dash app summarizing detector geometry if dash is installed."""
    try:
        from dash import Dash, html
    except ImportError:
        return None

    from visualizer.core.geometry_loader import load_geometry

    geom = load_geometry(geometry_file) if geometry_file else {"metadata": {}, "volumes": [], "groups": {}}
    det_name = geom.get("metadata", {}).get("detector", "Lorenzetti")
    n_vols = len(geom.get("volumes", []))

    app = Dash(__name__, requests_pathname_prefix=requests_pathname_prefix)
    app.layout = html.Div(
        style={"fontFamily": "Inter, sans-serif", "padding": "24px", "background": "#0f172a", "color": "#e2e8f0"},
        children=[
            html.H2(f"Lorenzetti GeoView — {det_name}"),
            html.P(f"Loaded {n_vols} volumes across {len(geom.get('groups', {}))} subsystem groups."),
            html.A("Open Interactive 3D & 2D Editor →", href="/", style={"color": "#38bdf8"}),
        ],
    )
    return app
