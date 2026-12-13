"""Plotly 2D figure builders for Longitudinal (R-Z) and Transverse (X-Y) views."""

from typing import Any, Dict, List, Optional
import math
import plotly.graph_objects as go

from visualizer.domain.palettes import get_preset_colors


def _resolve_color(vol: Dict[str, Any], theme: Dict[str, Any]) -> Optional[str]:
    if vol["group"] in theme.get("hidden_groups", []) or vol["name"] in theme.get("hidden_volumes", []):
        return None
    if vol["name"] in theme.get("volume_colors", {}):
        return theme["volume_colors"][vol["name"]]
    if vol["group"] in theme.get("group_colors", {}):
        return theme["group_colors"][vol["group"]]
    preset = get_preset_colors(theme.get("preset", "atlas_classic"))
    return preset.get(vol["group"], vol.get("color", "#64748b"))


def build_rz_figure(
    geometry: Dict[str, Any],
    theme: Dict[str, Any],
    *,
    symmetry: str = "upper_half",
    show_grid: bool = True,
    show_eta_rays: bool = True,
    show_solenoid: bool = True,
    show_dimensions: bool = True,
    labels: Optional[List[Dict[str, Any]]] = None,
    ui_theme: str = "light",
    event: Optional[Dict[str, Any]] = None,
    energy_scale: str = "log",
) -> go.Figure:
    """Builds interactive 2D R-Z longitudinal view with editable/draggable annotations."""
    fig = go.Figure()
    volumes = geometry.get("volumes", [])
    rmax_all = max((float(v["rmax"]) for v in volumes), default=4500.0)
    zmax_all = max((max(abs(float(v["zmin"])), abs(float(v["zmax"]))) for v in volumes), default=6500.0)

    seen_groups = set()
    for vol in volumes:
        if vol.get("is_solenoid") and not show_solenoid:
            continue
        color = _resolve_color(vol, theme)
        if color is None:
            continue
        z0, z1 = float(vol["zmin"]), float(vol["zmax"])
        if symmetry == "quadrant":
            z0 = max(0.0, z0)
            if z1 <= z0:
                continue
        r0, r1 = float(vol["rmin"]), float(vol["rmax"])

        signs = (1.0, -1.0) if symmetry == "full" else (1.0,)
        for s in signs:
            show_leg = vol["group"] not in seen_groups
            seen_groups.add(vol["group"])
            fig.add_trace(
                go.Scatter(
                    x=[z0, z1, z1, z0, z0],
                    y=[s * r0, s * r0, s * r1, s * r1, s * r0],
                    fill="toself",
                    fillcolor=color,
                    opacity=0.72,
                    line={"color": "#0E2942", "width": 1},
                    mode="lines",
                    name=vol["group"],
                    legendgroup=vol["group"],
                    showlegend=show_leg,
                    hovertemplate=f"<b>{vol['name']}</b> ({vol['group']})<br>"
                    f"R: {r0:.0f}–{r1:.0f} mm<br>Z: {z0:.0f}–{z1:.0f} mm<extra></extra>",
                )
            )

    if show_eta_rays:
        for eta in (0.5, 1.0, 1.5, 2.0, 2.5, 3.2):
            theta = 2.0 * math.atan(math.exp(-eta))
            r_end = min(rmax_all * 1.05, zmax_all * math.tan(theta))
            z_end = r_end / math.tan(theta) if math.tan(theta) > 1e-6 else zmax_all
            for s_z in (1.0,) if symmetry == "quadrant" else (1.0, -1.0):
                fig.add_trace(
                    go.Scatter(
                        x=[0.0, s_z * z_end],
                        y=[0.0, r_end],
                        mode="lines",
                        line={"color": "rgba(100,116,139,0.4)", "dash": "dot", "width": 1},
                        showlegend=False,
                        hoverinfo="skip",
                    )
                )

    if event and event.get("cells"):
        cx, cy, ce = [], [], []
        for c in event["cells"]:
            zmid = 0.5 * (c["zmin"] + c["zmax"]) if c["zmax"] != c["zmin"] else 0.0
            rmid = 0.5 * (c["rmin"] + c["rmax"]) if c["rmax"] > 0 else 1800.0
            if symmetry == "quadrant" and zmid < 0:
                continue
            cx.append(zmid)
            cy.append(rmid)
            val = max(1e-3, float(c["energy"]))
            ce.append(math.log10(val) if energy_scale == "log" else val)
        if cx:
            fig.add_trace(
                go.Scatter(
                    x=cx,
                    y=cy,
                    mode="markers",
                    marker={
                        "symbol": "square",
                        "size": 7,
                        "color": ce,
                        "colorscale": "Inferno",
                        "colorbar": {
                            "title": "log10(E/MeV)" if energy_scale == "log" else "E [MeV]",
                            "thickness": 14,
                        },
                    },
                    name="Células",
                )
            )

    annotations = []
    for lbl in (labels or geometry.get("default_labels", [])):
        annotations.append(
            {
                "x": lbl["x"],
                "y": lbl["y"],
                "ax": lbl.get("ax", 0),
                "ay": lbl.get("ay", -24),
                "text": lbl["text"],
                "showarrow": lbl.get("show_arrow", True),
                "arrowhead": 2,
                "font": {"size": lbl.get("font_size", 12)},
            }
        )
    if show_dimensions:
        annotations.append(
            {
                "x": zmax_all * 1.03,
                "y": rmax_all * 0.5,
                "text": f"R_max = {rmax_all:.0f} mm",
                "showarrow": False,
                "font": {"size": 11},
            }
        )
        annotations.append(
            {
                "x": 0.0 if symmetry != "quadrant" else zmax_all * 0.5,
                "y": rmax_all * 1.06,
                "text": f"L_Z = {2.0 * zmax_all:.0f} mm",
                "showarrow": False,
                "font": {"size": 11},
            }
        )

    is_dark = ui_theme == "dark"
    bg = "#0E2942" if is_dark else "#FFFFFF"
    fg = "#EAF0F6" if is_dark else "#212529"
    grid_c = "#223548" if is_dark else "#E9ECEF"

    fig.update_layout(
        margin={"l": 55, "r": 20, "t": 20, "b": 45},
        paper_bgcolor=bg,
        plot_bgcolor=bg,
        font={"color": fg},
        xaxis={"title": "Z [mm]", "gridcolor": grid_c, "zerolinecolor": grid_c},
        yaxis={
            "title": "R [mm]",
            "scaleanchor": "x",
            "scaleratio": 1,
            "gridcolor": grid_c,
            "zerolinecolor": grid_c,
        },
        annotations=annotations,
        height=600,
    )
    return fig


def build_xy_figure(
    geometry: Dict[str, Any],
    theme: Dict[str, Any],
    *,
    z_slice: float = 0.0,
    show_phi_grid: bool = True,
    ui_theme: str = "light",
    event: Optional[Dict[str, Any]] = None,
) -> go.Figure:
    """Builds interactive 2D X-Y transverse slice with exact annular cell sectors."""
    fig = go.Figure()
    volumes = geometry.get("volumes", [])
    rmax_all = max((float(v["rmax"]) for v in volumes), default=4500.0)

    n_pts = 72
    angles = [2.0 * math.pi * k / n_pts for k in range(n_pts + 1)]
    seen_groups = set()

    for vol in volumes:
        color = _resolve_color(vol, theme)
        if color is None:
            continue
        z0, z1 = float(vol["zmin"]), float(vol["zmax"])
        if not (z0 <= z_slice <= z1):
            continue
        r0, r1 = float(vol["rmin"]), float(vol["rmax"])
        xs = [r1 * math.cos(a) for a in angles] + [r0 * math.cos(a) for a in reversed(angles)]
        ys = [r1 * math.sin(a) for a in angles] + [r0 * math.sin(a) for a in reversed(angles)]
        show_leg = vol["group"] not in seen_groups
        seen_groups.add(vol["group"])
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                fill="toself",
                fillcolor=color,
                opacity=0.72,
                line={"color": "#0E2942", "width": 1},
                mode="lines",
                name=vol["group"],
                legendgroup=vol["group"],
                showlegend=show_leg,
                hovertemplate=f"<b>{vol['name']}</b> ({vol['group']})<br>R: {r0:.0f}–{r1:.0f} mm<extra></extra>",
            )
        )

    if show_phi_grid:
        for k in range(16):
            a = 2.0 * math.pi * k / 16
            fig.add_trace(
                go.Scatter(
                    x=[0.0, rmax_all * 1.05 * math.cos(a)],
                    y=[0.0, rmax_all * 1.05 * math.sin(a)],
                    mode="lines",
                    line={"color": "rgba(100,116,139,0.3)", "dash": "dot", "width": 1},
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

    is_dark = ui_theme == "dark"
    bg = "#0E2942" if is_dark else "#FFFFFF"
    fg = "#EAF0F6" if is_dark else "#212529"
    grid_c = "#223548" if is_dark else "#E9ECEF"

    fig.update_layout(
        margin={"l": 55, "r": 20, "t": 20, "b": 45},
        paper_bgcolor=bg,
        plot_bgcolor=bg,
        font={"color": fg},
        xaxis={"title": "X [mm]", "gridcolor": grid_c, "zerolinecolor": grid_c},
        yaxis={
            "title": "Y [mm]",
            "scaleanchor": "x",
            "scaleratio": 1,
            "gridcolor": grid_c,
            "zerolinecolor": grid_c,
        },
        height=600,
    )
    return fig
