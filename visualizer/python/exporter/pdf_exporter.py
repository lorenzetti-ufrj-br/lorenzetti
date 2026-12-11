"""
pdf_exporter.py - 100% mathematically vectorized PDF/SVG/PNG exporter for Lorenzetti.

Supports:
  - Longitudinal 2D cross-section (view='rz') with custom colors, draggable labels,
    leader lines, dimensional callouts, eta rays, and magnetic field envelope.
  - Transverse 2D cross-section (view='xy') at any z_slice_mm.
  - True 3D vector projection (view='3d') from the exact Three.js Camera3DConfig
    (position, target, up, fov, wedge_angle, axial_cut) using depth-sorted PolyCollection.
"""

from typing import Any, Dict, List, Optional, Tuple, Union
import io
import math
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import PolyCollection

from visualizer.core.color_palettes import resolve_volume_color
from visualizer.core.geometry_loader import classify_volume_group, load_geometry, volume_bounds
from visualizer.core.models import Camera3DConfig, DrawingConfig
from visualizer.viewer.scene_2d import build_default_2d_config

__all__ = ["VectorPdfExporter", "export_vector_pdf"]


def _rgba_hex_darken(hex_color: str, factor: float = 0.72) -> Tuple[float, float, float]:
    """Returns a darkened RGB tuple for polygon edges / 3D shading."""
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return (0.2, 0.2, 0.2)
    r = int(c[0:2], 16) / 255.0
    g = int(c[2:4], 16) / 255.0
    b = int(c[4:6], 16) / 255.0
    return (max(0.0, min(1.0, r * factor)), max(0.0, min(1.0, g * factor)), max(0.0, min(1.0, b * factor)))


class VectorPdfExporter:
    """Renders 1:1 vectorized 2D (R-Z, X-Y) and 3D detector drawings to PDF, SVG, or PNG."""

    def __init__(self, geometry_data_or_file: Union[str, Dict[str, Any], Any]) -> None:
        if hasattr(geometry_data_or_file, "to_dict"):
            raw = geometry_data_or_file.to_dict()
            self.data = self._enrich(raw)
        elif isinstance(geometry_data_or_file, str):
            self.data = load_geometry(geometry_data_or_file)
        elif isinstance(geometry_data_or_file, dict):
            self.data = self._enrich(geometry_data_or_file)
        else:
            self.data = {"metadata": {}, "volumes": [], "groups": {}}

        self.volumes: List[Dict[str, Any]] = self.data.get("volumes", [])

    @staticmethod
    def _enrich(data: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(data)
        groups: Dict[str, List[str]] = {}
        vols = []
        for v in out.get("volumes", []):
            vc = dict(v)
            grp = vc.get("group") or classify_volume_group(vc)
            rmin, rmax, zmin, zmax = volume_bounds(vc)
            vc["group"] = grp
            vc["bounds"] = {"rmin": rmin, "rmax": rmax, "zmin": zmin, "zmax": zmax}
            groups.setdefault(grp, []).append(vc["name"])
            vols.append(vc)
        out["volumes"] = vols
        out["groups"] = groups
        return out

    def export(
        self,
        config: DrawingConfig,
        output: Union[str, io.BytesIO],
        event_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Exports the configured view ('rz', 'xy', or '3d') to a file path or BytesIO buffer."""
        if config.view == "3d":
            fig = self._render_3d(config)
        elif config.view == "xy":
            fig = self._render_xy(config, event_data=event_data)
        else:
            fig = self._render_rz(config, event_data=event_data)

        transparent = config.background == "transparent"
        facecolor = "#0f172a" if config.background == "dark" else "white"
        dpi = 600 if config.output_format == "png" else 300
        fig.savefig(
            output,
            format=config.output_format,
            bbox_inches="tight",
            facecolor=facecolor if not transparent else "none",
            transparent=transparent,
            dpi=dpi,
        )
        plt.close(fig)

    def _apply_theme_axes(self, fig: plt.Figure, ax: plt.Axes, config: DrawingConfig) -> str:
        """Applies light/dark/transparent background and returns foreground text color."""
        if config.background == "dark":
            fig.patch.set_facecolor("#0f172a")
            ax.set_facecolor("#0f172a")
            fg = "#e2e8f0"
        else:
            fig.patch.set_facecolor("white")
            ax.set_facecolor("white")
            fg = "#111827"
        for spine in ax.spines.values():
            spine.set_color(fg)
        ax.tick_params(colors=fg)
        ax.xaxis.label.set_color(fg)
        ax.yaxis.label.set_color(fg)
        ax.title.set_color(fg)
        return fg

    def _draw_annotations(self, ax: plt.Axes, config: DrawingConfig, fg: str) -> None:
        """Draws all visible draggable labels and dimensional callouts at exact user coordinates."""
        for lbl in config.labels:
            if not lbl.visible:
                continue
            txt_color = lbl.color if config.background != "dark" else fg
            weight = "bold" if lbl.bold else "normal"
            if lbl.show_leader:
                ax.annotate(
                    lbl.text,
                    xy=(lbl.anchor_x, lbl.anchor_y),
                    xytext=(lbl.x, lbl.y),
                    fontsize=lbl.fontsize,
                    color=txt_color,
                    fontweight=weight,
                    rotation=lbl.rotation,
                    ha="center",
                    va="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white" if config.background != "dark" else "#1e293b", ec=txt_color, lw=0.6, alpha=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=txt_color, lw=0.75, shrinkA=2, shrinkB=2),
                )
            else:
                ax.text(
                    lbl.x,
                    lbl.y,
                    lbl.text,
                    fontsize=lbl.fontsize,
                    color=txt_color,
                    fontweight=weight,
                    rotation=lbl.rotation,
                    ha="center",
                    va="center",
                )

        for dim in config.dimensions:
            if not dim.visible:
                continue
            dim_color = dim.color if config.background != "dark" else fg
            dim_text = (
                dim.text
                .replace("R_max", r"$R_{\max}$")
                .replace("L_Z", r"$L_Z$")
                .replace("R_min", r"$R_{\min}$")
            )
            ax.annotate(
                "",
                xy=(dim.x2, dim.y2),
                xytext=(dim.x1, dim.y1),
                arrowprops=dict(arrowstyle="<->", color=dim_color, lw=1.0),
            )
            ax.text(
                dim.text_x,
                dim.text_y,
                dim_text,
                fontsize=dim.fontsize,
                color=dim_color,
                ha="center",
                va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white" if config.background != "dark" else "#1e293b", ec="none", alpha=0.85),
            )

    def _draw_rz_cell_grid(self, ax: plt.Axes, vol: Dict[str, Any], sgn: float) -> None:
        """Draws eta cell grid lines inside an active volume in R-Z."""
        ro = vol.get("readout")
        if not ro:
            return
        d_eta = float(ro.get("delta_eta", 0.0))
        if d_eta <= 0.0:
            return
        b = vol["bounds"]
        r0, r1, z0, z1 = b["rmin"], b["rmax"], b["zmin"], b["zmax"]
        if r0 <= 0.0 or r1 <= r0:
            return
        if vol.get("plates") == "Vertical":
            abs_z0, abs_z1 = abs(z0), abs(z1)
            z_mid = 0.5 * (abs_z0 + abs_z1)
            eta_lo = math.asinh(z_mid / r1)
            eta_hi = math.asinh(z_mid / r0)
            step = max(d_eta, (eta_hi - eta_lo) / 14.0)
            eta = math.ceil(eta_lo / step) * step
            while eta <= eta_hi:
                ra = min(r1, max(r0, abs_z0 / math.sinh(eta)))
                rb = min(r1, max(r0, abs_z1 / math.sinh(eta)))
                ax.plot([z0, z1], [sgn * ra, sgn * rb], color="#111827", linewidth=0.25, alpha=0.4)
                eta += step
        else:
            eta_min = math.asinh(z0 / r0)
            eta_max = math.asinh(z1 / r0)
            step = max(d_eta, (eta_max - eta_min) / 80.0)
            eta = math.ceil(eta_min / step) * step
            while eta <= eta_max:
                za, zb = r0 * math.sinh(eta), r1 * math.sinh(eta)
                if z0 <= za <= z1 and z0 <= zb <= z1:
                    ax.plot([za, zb], [sgn * r0, sgn * r1], color="#111827", linewidth=0.25, alpha=0.35)
                eta += step

    def _draw_event_cells_rz(self, fig: plt.Figure, ax: plt.Axes, event_data: Dict[str, Any], config: DrawingConfig) -> None:
        """Paints energized HIT/ESD cells onto the R-Z view using a thermal colormap."""
        cells = event_data.get("cells", [])
        if not cells:
            return
        samp_vols: Dict[int, List[Dict[str, Any]]] = {}
        for v in self.volumes:
            ro = v.get("readout")
            if ro and "sampling" in ro:
                samp_vols.setdefault(int(ro["sampling"]), []).append(v)

        cmap = plt.get_cmap("inferno")
        e_vals = [c["e"] for c in cells]
        e_min = max(1.0, config.min_energy_mev)
        e_max = max(e_min * 2.0, max(e_vals))

        for c in cells:
            vlist = samp_vols.get(int(c.get("sampling", -1)))
            if not vlist:
                continue
            eta = c["eta"]
            vol = vlist[0] if len(vlist) == 1 else next((v for v in vlist if (v["bounds"]["zmax"] > 0 if eta >= 0 else v["bounds"]["zmin"] < 0)), vlist[0])
            b = vol["bounds"]
            r0, r1, z0, z1 = b["rmin"], b["rmax"], b["zmin"], b["zmax"]
            deta = max(0.003, c["deta"])
            e = c["e"]
            if config.energy_scale == "log":
                norm = (math.log10(max(e, e_min)) - math.log10(e_min)) / max(1e-6, math.log10(e_max) - math.log10(e_min))
            else:
                norm = (e - e_min) / max(1e-6, e_max - e_min)
            col = cmap(max(0.05, min(1.0, norm)))
            if vol.get("plates") == "Vertical" and abs(eta) > 0.2:
                ae = abs(eta)
                raw_r0a = abs(z0) / math.sinh(max(0.1, ae + 0.5 * deta))
                raw_r0b = abs(z0) / math.sinh(max(0.1, ae - 0.5 * deta))
                raw_r1a = abs(z1) / math.sinh(max(0.1, ae + 0.5 * deta))
                raw_r1b = abs(z1) / math.sinh(max(0.1, ae - 0.5 * deta))
                if max(raw_r0b, raw_r1b) < r0 or min(raw_r0a, raw_r1a) > r1:
                    continue
                clamp_r = lambda r: min(r1, max(r0, r))
                pts = [(z0, clamp_r(raw_r0a)), (z1, clamp_r(raw_r1a)), (z1, clamp_r(raw_r1b)), (z0, clamp_r(raw_r0b))]
            else:
                raw_z = [
                    r0 * math.sinh(eta - 0.5 * deta),
                    r1 * math.sinh(eta - 0.5 * deta),
                    r1 * math.sinh(eta + 0.5 * deta),
                    r0 * math.sinh(eta + 0.5 * deta),
                ]
                if max(raw_z) < z0 or min(raw_z) > z1:
                    continue
                clamp_z = lambda z: min(z1, max(z0, z))
                pts = [(clamp_z(raw_z[0]), r0), (clamp_z(raw_z[1]), r1), (clamp_z(raw_z[2]), r1), (clamp_z(raw_z[3]), r0)]
            ax.add_patch(patches.Polygon(pts, closed=True, facecolor=col, edgecolor="none", alpha=0.95, zorder=8))

        sm = plt.cm.ScalarMappable(
            cmap=cmap,
            norm=matplotlib.colors.LogNorm(vmin=e_min, vmax=e_max) if config.energy_scale == "log" else matplotlib.colors.Normalize(vmin=e_min, vmax=e_max),
        )
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.02)
        cbar.set_label("Cell Energy [MeV]", fontsize=8.5)

    def _render_rz(self, config: DrawingConfig, event_data: Optional[Dict[str, Any]] = None) -> plt.Figure:
        """Renders longitudinal R-Z vector cross-section."""
        fig, ax = plt.subplots(figsize=config.figsize)
        fg = self._apply_theme_axes(fig, ax, config)
        hidden = set(config.hidden_volumes)

        max_r = 4500.0
        max_z = 6500.0
        legend_handles: Dict[str, patches.Patch] = {}

        for vol in self.volumes:
            if vol["name"] in hidden:
                continue
            b = vol["bounds"]
            max_r = max(max_r, b["rmax"])
            max_z = max(max_z, abs(b["zmin"]), abs(b["zmax"]))
            grp = vol["group"]
            color = resolve_volume_color(vol["name"], grp, config.colors)
            alpha = config.colors.opacities.get(vol["name"], 0.85)
            edge = _rgba_hex_darken(color, 0.55)

            signs = [1.0] if config.symmetry in ("quadrant", "upper_half") else [1.0, -1.0]
            for sgn in signs:
                if vol.get("plates") == "Polycone" and vol.get("polycone"):
                    pc = vol["polycone"]
                    zs = pc["z"]
                    rmins = pc["rmin"]
                    rmaxs = pc["rmax"]
                    pts = [(z, sgn * r) for z, r in zip(zs, rmins)] + [
                        (z, sgn * r) for z, r in zip(reversed(zs), reversed(rmaxs))
                    ]
                    poly = patches.Polygon(pts, closed=True, facecolor=color, edgecolor=edge, linewidth=0.7, alpha=alpha)
                    ax.add_patch(poly)
                else:
                    y0 = sgn * b["rmin"] if sgn > 0 else -b["rmax"]
                    rect = patches.Rectangle(
                        (b["zmin"], y0),
                        b["zmax"] - b["zmin"],
                        b["rmax"] - b["rmin"],
                        facecolor=color,
                        edgecolor=edge,
                        linewidth=0.6,
                        alpha=alpha,
                    )
                    ax.add_patch(rect)
                if config.show_cells:
                    self._draw_rz_cell_grid(ax, vol, sgn)

            if grp not in legend_handles:
                legend_handles[grp] = patches.Patch(facecolor=color, edgecolor=edge, label=grp)

            # Optional magnetic field envelope from DM::Solenoid
            if config.show_magfield and vol.get("magnetic_field"):
                mf = vol["magnetic_field"]
                fr = float(mf.get("field_r_max", 4500.0))
                fz = float(mf.get("field_z_max", 6500.0))
                rect_mf = patches.Rectangle(
                    (-fz, 0.0),
                    2.0 * fz,
                    fr,
                    fill=False,
                    edgecolor="#dc2626",
                    linestyle="--",
                    linewidth=1.0,
                    alpha=0.7,
                )
                ax.add_patch(rect_mf)

        # Pseudorapidity rays
        if config.show_eta_rays:
            ray_len = math.hypot(max_z * 1.05, max_r * 1.05)
            for eta in config.eta_values:
                theta = 2.0 * math.atan(math.exp(-eta))
                for sgn_z in ([1.0] if config.symmetry == "quadrant" else [-1.0, 1.0]):
                    if eta == 0.0 and sgn_z < 0:
                        continue
                    rz_z = sgn_z * ray_len * math.cos(theta)
                    rz_r = ray_len * math.sin(theta)
                    # Clip ray to plot box
                    scale = min(
                        (max_z * 1.02 / abs(rz_z)) if abs(rz_z) > 1e-6 else 1e9,
                        (max_r * 1.04 / abs(rz_r)) if abs(rz_r) > 1e-6 else 1e9,
                    )
                    ex, ey = rz_z * scale, rz_r * scale
                    ax.plot([0.0, ex], [0.0, ey], color=fg, linestyle=":", linewidth=0.65, alpha=0.55)
                    if sgn_z > 0:
                        ax.text(ex, ey, f"η={eta:.1f}", fontsize=7.5, color=fg, alpha=0.75)

        ax.axhline(0.0, color=fg, linestyle="-.", linewidth=0.8, alpha=0.6)
        if event_data:
            self._draw_event_cells_rz(fig, ax, event_data, config)
        self._draw_annotations(ax, config, fg)

        z_lo = 0.0 if config.symmetry == "quadrant" else -max_z * 1.18
        r_lo = -max_r * 0.28 if config.symmetry != "full" else -max_r * 1.18
        ax.set_xlim(z_lo, max_z * 1.18)
        ax.set_ylim(r_lo, max_r * 1.32)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("Z [mm]")
        ax.set_ylabel("R [mm]")
        det_name = self.data.get("metadata", {}).get("detector", "Lorenzetti")
        ax.set_title(f"{det_name} — Longitudinal Cross-Section (R-Z)")
        if config.show_legend and legend_handles:
            ax.legend(handles=list(legend_handles.values()), loc="lower right", frameon=True, fontsize=8, ncol=2)
        ax.grid(True, linestyle=":", alpha=0.25)
        return fig

    def _render_xy(self, config: DrawingConfig, event_data: Optional[Dict[str, Any]] = None) -> plt.Figure:
        """Renders transverse X-Y (R-Phi) vector cross-section at config.z_slice_mm."""
        fig, ax = plt.subplots(figsize=config.figsize)
        fg = self._apply_theme_axes(fig, ax, config)
        hidden = set(config.hidden_volumes)
        z_slice = config.z_slice_mm

        max_r = 4500.0
        legend_handles: Dict[str, patches.Patch] = {}

        for vol in self.volumes:
            if vol["name"] in hidden:
                continue
            b = vol["bounds"]
            if not (b["zmin"] <= z_slice <= b["zmax"]):
                continue
            max_r = max(max_r, b["rmax"])
            grp = vol["group"]
            color = resolve_volume_color(vol["name"], grp, config.colors)
            alpha = config.colors.opacities.get(vol["name"], 0.85)
            edge = _rgba_hex_darken(color, 0.55)

            wedge = patches.Wedge(
                (0.0, 0.0),
                b["rmax"],
                0.0,
                360.0,
                width=max(1.0, b["rmax"] - b["rmin"]),
                facecolor=color,
                edgecolor=edge,
                linewidth=0.7,
                alpha=alpha,
            )
            ax.add_patch(wedge)
            if config.show_cells and vol.get("readout"):
                d_phi = float(vol["readout"].get("delta_phi", 0.0))
                if d_phi > 0.0:
                    n_phi = min(128, max(8, int(round(2.0 * math.pi / d_phi))))
                    for k in range(n_phi):
                        ang = k * (2.0 * math.pi / n_phi)
                        ax.plot(
                            [b["rmin"] * math.cos(ang), b["rmax"] * math.cos(ang)],
                            [b["rmin"] * math.sin(ang), b["rmax"] * math.sin(ang)],
                            color="#111827",
                            linewidth=0.25,
                            alpha=0.35,
                        )
            if grp not in legend_handles:
                legend_handles[grp] = patches.Patch(facecolor=color, edgecolor=edge, label=grp)

        if event_data and event_data.get("cells"):
            samp_bounds: Dict[int, Tuple[float, float]] = {}
            for v in self.volumes:
                ro = v.get("readout")
                b = v["bounds"]
                if ro and "sampling" in ro and b["zmin"] <= z_slice <= b["zmax"]:
                    samp_bounds[int(ro["sampling"])] = (b["rmin"], b["rmax"])
            cmap = plt.get_cmap("inferno")
            cells = [c for c in event_data["cells"] if int(c.get("sampling", -1)) in samp_bounds]
            if cells:
                e_min = max(1.0, config.min_energy_mev)
                e_max = max(e_min * 2.0, max(c["e"] for c in cells))
                for c in cells:
                    r0, r1 = samp_bounds[int(c["sampling"])]
                    phi_deg = math.degrees(c["phi"])
                    dphi_deg = max(1.0, math.degrees(c["dphi"]))
                    norm = (math.log10(max(c["e"], e_min)) - math.log10(e_min)) / max(1e-6, math.log10(e_max) - math.log10(e_min))
                    col = cmap(max(0.05, min(1.0, norm)))
                    ax.add_patch(patches.Wedge((0.0, 0.0), r1, phi_deg - 0.5 * dphi_deg, phi_deg + 0.5 * dphi_deg, width=max(1.0, r1 - r0), facecolor=col, edgecolor="none", alpha=0.92, zorder=8))
                sm = plt.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.LogNorm(vmin=e_min, vmax=e_max))
                sm.set_array([])
                fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.02).set_label("Cell Energy [MeV]", fontsize=8.5)

        self._draw_annotations(ax, config, fg)
        lim = max_r * 1.32
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("X [mm]")
        ax.set_ylabel("Y [mm]")
        det_name = self.data.get("metadata", {}).get("detector", "Lorenzetti")
        ax.set_title(f"{det_name} — Transverse Cross-Section (X-Y at Z = {z_slice:.0f} mm)")
        if config.show_legend and legend_handles:
            ax.legend(handles=list(legend_handles.values()), loc="lower right", frameon=True, fontsize=8, ncol=2)
        ax.grid(True, linestyle=":", alpha=0.25)
        return fig

    def _render_3d(self, config: DrawingConfig) -> plt.Figure:
        """
        Renders a 100% vector 3D perspective projection matching the exact Three.js camera
        (position, target, up, fov, wedge_angle, axial_cut) using depth-sorted PolyCollection.
        """
        cam = config.camera_3d or Camera3DConfig()
        fig, ax = plt.subplots(figsize=config.figsize)
        fg = self._apply_theme_axes(fig, ax, config)
        hidden = set(config.hidden_volumes)

        eye = np.array(cam.position, dtype=float)
        target = np.array(cam.target, dtype=float)
        up = np.array(cam.up, dtype=float)

        forward = target - eye
        f_norm = np.linalg.norm(forward)
        if f_norm < 1e-6:
            forward = np.array([0.0, 0.0, -1.0])
        else:
            forward /= f_norm
        right = np.cross(forward, up)
        r_norm = np.linalg.norm(right)
        if r_norm < 1e-6:
            right = np.array([1.0, 0.0, 0.0])
        else:
            right /= r_norm
        true_up = np.cross(right, forward)

        # Light direction from camera upper-right for clean 3D shading
        light_dir = forward * -0.65 + true_up * 0.55 + right * 0.52
        light_dir /= np.linalg.norm(light_dir)

        focal = 1.0 / math.tan(math.radians(cam.fov) * 0.5)
        wedge_rad = math.radians(max(10.0, min(360.0, cam.wedge_angle)))
        n_seg = 24
        phis = np.linspace(0.0, wedge_rad, n_seg + 1)

        polys_2d: List[np.ndarray] = []
        face_colors: List[Tuple[float, float, float, float]] = []
        edge_colors: List[Tuple[float, float, float, float]] = []
        depths: List[float] = []

        def add_quad(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray, base_hex: str, alpha: float) -> None:
            pts = np.stack([p0, p1, p2, p3])
            rel = pts - eye
            cz = rel @ forward
            if np.any(cz <= 10.0):
                return
            cx = (rel @ right) * focal / cz
            cy = (rel @ true_up) * focal / cz
            normal = np.cross(p1 - p0, p3 - p0)
            nn = np.linalg.norm(normal)
            shade = 0.78
            if nn > 1e-6:
                normal /= nn
                shade = 0.55 + 0.45 * abs(float(np.dot(normal, light_dir)))
            rgb = _rgba_hex_darken(base_hex, shade)
            polys_2d.append(np.column_stack([cx, cy]))
            face_colors.append((rgb[0], rgb[1], rgb[2], alpha))
            edge_colors.append((rgb[0] * 0.6, rgb[1] * 0.6, rgb[2] * 0.6, min(1.0, alpha + 0.1)))
            depths.append(float(np.mean(cz)))

        for vol in self.volumes:
            if vol["name"] in hidden:
                continue
            b = vol["bounds"]
            z0, z1 = b["zmin"], b["zmax"]
            if cam.axial_cut:
                if z1 <= 0.0:
                    continue
                z0 = max(0.0, z0)
            r0, r1 = b["rmin"], b["rmax"]
            if r1 <= r0 or z1 <= z0:
                continue

            color = resolve_volume_color(vol["name"], vol["group"], config.colors)
            alpha = config.colors.opacities.get(vol["name"], cam.global_opacity)

            # Outer & inner cylindrical shells + front/back endcaps
            for i in range(n_seg):
                c0, s0 = math.cos(phis[i]), math.sin(phis[i])
                c1, s1 = math.cos(phis[i + 1]), math.sin(phis[i + 1])
                # Outer barrel
                add_quad(
                    np.array([r1 * c0, r1 * s0, z0]),
                    np.array([r1 * c1, r1 * s1, z0]),
                    np.array([r1 * c1, r1 * s1, z1]),
                    np.array([r1 * c0, r1 * s0, z1]),
                    color,
                    alpha,
                )
                # Endcaps at z0 and z1
                for z_end in (z0, z1):
                    add_quad(
                        np.array([r0 * c0, r0 * s0, z_end]),
                        np.array([r1 * c0, r1 * s0, z_end]),
                        np.array([r1 * c1, r1 * s1, z_end]),
                        np.array([r0 * c1, r0 * s1, z_end]),
                        color,
                        alpha,
                    )

            # Cut faces when wedge < 360 deg
            if cam.wedge_angle < 359.5:
                for phi_cut in (0.0, wedge_rad):
                    cc, ss = math.cos(phi_cut), math.sin(phi_cut)
                    add_quad(
                        np.array([r0 * cc, r0 * ss, z0]),
                        np.array([r1 * cc, r1 * ss, z0]),
                        np.array([r1 * cc, r1 * ss, z1]),
                        np.array([r0 * cc, r0 * ss, z1]),
                        color,
                        alpha,
                    )

        if polys_2d:
            order = np.argsort(depths)[::-1]  # Painter's algorithm: far to near
            sorted_polys = [polys_2d[i] for i in order]
            sorted_fc = [face_colors[i] for i in order]
            sorted_ec = [edge_colors[i] for i in order]
            coll = PolyCollection(sorted_polys, facecolors=sorted_fc, edgecolors=sorted_ec, linewidths=0.25)
            ax.add_collection(coll)
            all_pts = np.vstack(sorted_polys)
            pad = 0.08 * max(np.ptp(all_pts[:, 0]), np.ptp(all_pts[:, 1]), 0.1)
            ax.set_xlim(all_pts[:, 0].min() - pad, all_pts[:, 0].max() + pad)
            ax.set_ylim(all_pts[:, 1].min() - pad, all_pts[:, 1].max() + pad)

        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
        det_name = self.data.get("metadata", {}).get("detector", "Lorenzetti")
        ax.set_title(f"{det_name} — 3D Vector View (Wedge {cam.wedge_angle:.0f}°)", color=fg)
        return fig


def export_vector_pdf(
    geometry_file: str,
    output_filepath: str,
    view: str = "rz",
    config: Optional[DrawingConfig] = None,
    event_data: Optional[Dict[str, Any]] = None,
) -> None:
    """Convenience helper to export a geometry JSON file directly to vector PDF/SVG/PNG."""
    exporter = VectorPdfExporter(geometry_file)
    if config is None:
        if view == "3d":
            config = DrawingConfig(view="3d", camera_3d=Camera3DConfig())
        else:
            config = build_default_2d_config(exporter.data, view="xy" if view == "xy" else "rz")
    exporter.export(config, output_filepath, event_data=event_data)
