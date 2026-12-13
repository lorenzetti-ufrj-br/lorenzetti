"""Plotly 3D figure builder (Mesh3d cylinders, wedge/axial cut, opacity, eta/phi grid, event display)."""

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


def _cylinder_mesh(
    rmin: float,
    rmax: float,
    zmin: float,
    zmax: float,
    wedge_deg: float,
    n_phi: int = 28,
) -> tuple[List[float], List[float], List[float], List[int], List[int], List[int]]:
    """Generates outer + inner cylindrical shell triangles for Mesh3d."""
    phi_max = math.radians(max(15.0, min(360.0, wedge_deg)))
    phis = [phi_max * k / n_phi for k in range(n_phi + 1)]
    x, y, z = [], [], []
    for r in (rmax, rmin):
        for zv in (zmin, zmax):
            for p in phis:
                x.append(r * math.cos(p))
                y.append(r * math.sin(p))
                z.append(zv)

    stride = n_phi + 1
    i_idx, j_idx, k_idx = [], [], []
    # Outer wall (ring 0 -> ring 1)
    for k in range(n_phi):
        a, b = k, k + 1
        c, d = stride + k, stride + k + 1
        i_idx.extend([a, b])
        j_idx.extend([c, c])
        k_idx.extend([b, d])
    return x, y, z, i_idx, j_idx, k_idx


def build_3d_figure(
    geometry: Dict[str, Any],
    theme: Dict[str, Any],
    *,
    wedge_deg: float = 270.0,
    axial_cut: bool = False,
    opacity: float = 0.65,
    show_grid: bool = False,
    show_solenoid: bool = True,
    horizontal: bool = False,
    ui_theme: str = "light",
    event: Optional[Dict[str, Any]] = None,
) -> go.Figure:
    """Builds interactive 3D detector figure aligned with light/dark dashboard theme."""
    fig = go.Figure()
    volumes = geometry.get("volumes", [])

    for vol in volumes:
        if vol.get("is_solenoid") and not show_solenoid:
            continue
        color = _resolve_color(vol, theme)
        if color is None:
            continue
        zmin = max(0.0, float(vol["zmin"])) if axial_cut else float(vol["zmin"])
        zmax = float(vol["zmax"])
        if zmax <= zmin:
            continue
        x, y, z, ii, jj, kk = _cylinder_mesh(
            float(vol["rmin"]), float(vol["rmax"]), zmin, zmax, wedge_deg
        )
        fig.add_trace(
            go.Mesh3d(
                x=x,
                y=y,
                z=z,
                i=ii,
                j=jj,
                k=kk,
                color=color,
                opacity=opacity,
                name=vol["name"],
                legendgroup=vol["group"],
                showlegend=False,
                hovertemplate=f"<b>{vol['name']}</b> ({vol['group']})<br>"
                f"R: {vol['rmin']:.0f}–{vol['rmax']:.0f} mm<br>"
                f"Z: {vol['zmin']:.0f}–{vol['zmax']:.0f} mm<extra></extra>",
            )
        )

    if show_grid and volumes:
        rmax = max(float(v["rmax"]) for v in volumes)
        zmax = max(max(abs(float(v["zmin"])), abs(float(v["zmax"]))) for v in volumes)
        gx, gy, gz = [], [], []
        for phi_deg in range(0, int(wedge_deg) + 1, 30):
            p = math.radians(phi_deg)
            gx.extend([rmax * math.cos(p), rmax * math.cos(p), None])
            gy.extend([rmax * math.sin(p), rmax * math.sin(p), None])
            gz.extend([-zmax if not axial_cut else 0.0, zmax, None])
        fig.add_trace(
            go.Scatter3d(
                x=gx,
                y=gy,
                z=gz,
                mode="lines",
                line={"color": "rgba(148,163,184,0.45)", "width": 1},
                name="Grade (η, φ)",
                hoverinfo="skip",
            )
        )

    if event and event.get("cells"):
        cx, cy, cz, ce = [], [], [], []
        for c in event["cells"]:
            rmid = 0.5 * (c["rmin"] + c["rmax"]) if c["rmax"] > 0 else 1800.0
            zmid = 0.5 * (c["zmin"] + c["zmax"]) if c["zmax"] != c["zmin"] else rmid * math.sinh(c["eta"])
            cx.append(rmid * math.cos(c["phi"]))
            cy.append(rmid * math.sin(c["phi"]))
            cz.append(zmid)
            ce.append(max(1e-3, float(c["energy"])))
        fig.add_trace(
            go.Scatter3d(
                x=cx,
                y=cy,
                z=cz,
                mode="markers",
                marker={
                    "size": 5,
                    "color": ce,
                    "colorscale": "Inferno",
                    "colorbar": {"title": "E [MeV]", "thickness": 14},
                },
                name="Células HIT/ESD",
            )
        )

    is_dark = ui_theme == "dark"
    bg = "#0E2942" if is_dark else "#FFFFFF"
    fg = "#EAF0F6" if is_dark else "#212529"

    camera = (
        {"eye": {"x": 0.0, "y": 2.2, "z": 0.0}, "up": {"x": 1.0, "y": 0.0, "z": 0.0}}
        if horizontal
        else {"eye": {"x": 1.6, "y": 1.4, "z": 1.1}, "up": {"x": 0.0, "y": 1.0, "z": 0.0}}
    )

    fig.update_layout(
        margin={"l": 0, "r": 0, "t": 10, "b": 0},
        paper_bgcolor=bg,
        font={"color": fg},
        scene={
            "aspectmode": "data",
            "bgcolor": bg,
            "camera": camera,
            "xaxis": {"title": "X [mm]"},
            "yaxis": {"title": "Y [mm]"},
            "zaxis": {"title": "Z [mm]"},
        },
        height=620,
    )
    return fig
