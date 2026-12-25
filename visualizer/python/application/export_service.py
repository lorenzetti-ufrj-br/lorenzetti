"""Vector PDF/SVG/PNG export service using Matplotlib Agg backend."""

from io import BytesIO
from typing import Dict, List, Optional, Tuple
import base64
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Wedge
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from visualizer.domain.drawing import ExportRequest
from visualizer.domain.event import EventPayload
from visualizer.domain.geometry import VolumeBounds
from visualizer.domain.palettes import get_preset_colors

PAGE_SIZES: Dict[str, Tuple[float, float]] = {
    "a4_landscape": (11.69, 8.27),
    "a4_portrait": (8.27, 11.69),
    "slide_16_9": (13.33, 7.50),
    "article_col": (7.00, 4.50),
}


class ExportService:
    """Renders 100% vector PDF/SVG or 600 DPI PNG figures from domain models."""

    def export_bytes(
        self,
        req: ExportRequest,
        volumes: List[VolumeBounds],
        detector_name: str,
        event: Optional[EventPayload] = None,
    ) -> Tuple[bytes, str]:
        """Renders the requested view (rz, xy, 3d, or 3-page report) and returns (bytes, mime_type)."""
        figsize = PAGE_SIZES.get(req.page_size, PAGE_SIZES["a4_landscape"])
        buf = BytesIO()

        if req.view == "report" and req.fmt == "pdf":
            with PdfPages(buf) as pdf:
                for sub_view in ("rz", "xy", "3d"):
                    fig = self._build_figure(sub_view, req, volumes, detector_name, figsize, event)
                    pdf.savefig(fig, transparent=req.transparent_bg, bbox_inches="tight")
                    plt.close(fig)
            return buf.getvalue(), "application/pdf"

        view = "rz" if req.view == "report" else req.view
        if view == "3d" and req.fmt == "png" and req.snapshot_3d_b64 and not req.title and not req.show_legend:
            raw_b64 = req.snapshot_3d_b64.split(",", 1)[-1]
            return base64.b64decode(raw_b64), "image/png"

        fig = self._build_figure(view, req, volumes, detector_name, figsize, event)
        dpi = int(req.dpi) if req.fmt == "png" else 300
        fig.savefig(buf, format=req.fmt, dpi=dpi, transparent=req.transparent_bg, bbox_inches="tight")
        plt.close(fig)

        mime = {
            "pdf": "application/pdf",
            "svg": "image/svg+xml",
            "png": "image/png",
        }[req.fmt]
        return buf.getvalue(), mime

    def _resolve_color(self, vol: VolumeBounds, req: ExportRequest) -> Optional[str]:
        if vol.group in req.theme.hidden_groups or vol.name in req.theme.hidden_volumes:
            return None
        if vol.name in req.theme.volume_colors:
            return req.theme.volume_colors[vol.name]
        if vol.group in req.theme.group_colors:
            return req.theme.group_colors[vol.group]
        preset = get_preset_colors(req.theme.preset)
        return preset.get(vol.group, vol.color)

    @staticmethod
    def _resolve_opacity(vol: VolumeBounds, req: ExportRequest) -> float:
        if vol.name in req.theme.volume_opacities:
            val = float(req.theme.volume_opacities[vol.name])
        elif vol.group in req.theme.group_opacities:
            val = float(req.theme.group_opacities[vol.group])
        else:
            val = float(req.drawing.opacity)
        return max(0.05, min(1.0, val))

    @staticmethod
    def _resolve_hatch(vol: VolumeBounds, req: ExportRequest) -> Optional[str]:
        pat = req.theme.volume_patterns.get(vol.name, "solid")
        return {
            "hatch_diag": "///",
            "hatch_cross": "xxx",
            "hatch_dots": "...",
        }.get(pat)

    def _build_figure(
        self,
        view: str,
        req: ExportRequest,
        volumes: List[VolumeBounds],
        detector_name: str,
        figsize: Tuple[float, float],
        event: Optional[EventPayload],
    ):
        fig, ax = plt.subplots(figsize=figsize)
        title = req.title or f"{detector_name} — {view.upper()} View"
        ax.set_title(title, fontsize=13, fontweight="bold", color="#0E2942", pad=12)

        legend_handles: Dict[str, Rectangle] = {}
        rmax_all = max((v.rmax for v in volumes), default=4500.0)
        zmax_all = max((max(abs(v.zmin), abs(v.zmax)) for v in volumes), default=6500.0)

        if view == "3d":
            if req.fmt == "png" and req.snapshot_3d_b64:
                raw_b64 = req.snapshot_3d_b64.split(",", 1)[-1]
                img = mpimg.imread(BytesIO(base64.b64decode(raw_b64)), format="png")
                ax.imshow(img)
                ax.axis("off")
                for v in volumes:
                    color = self._resolve_color(v, req)
                    if color is not None:
                        legend_handles.setdefault(v.group, Rectangle((0, 0), 1, 1, facecolor=color))
                if req.show_legend and legend_handles:
                    ax.legend(
                        legend_handles.values(),
                        legend_handles.keys(),
                        loc="upper right",
                        frameon=True,
                        fontsize=8,
                    )
                return fig
            plt.close(fig)
            return self._build_3d_vector_figure(req, volumes, detector_name, figsize)

        if view == "xy":
            z_slice = req.drawing.z_slice
            for v in volumes:
                color = self._resolve_color(v, req)
                if color is None:
                    continue
                if not (v.zmin <= z_slice <= v.zmax or v.zmin <= -z_slice <= v.zmax):
                    continue
                ring = Wedge(
                    (0.0, 0.0),
                    v.rmax,
                    0,
                    360,
                    width=max(0.0, v.rmax - v.rmin),
                    facecolor=color,
                    edgecolor="#0E2942",
                    linewidth=0.5,
                    alpha=0.75 * self._resolve_opacity(v, req),
                    hatch=self._resolve_hatch(v, req),
                )
                ax.add_patch(ring)
                legend_handles.setdefault(v.group, Rectangle((0, 0), 1, 1, facecolor=color))

            for lbl in req.drawing.labels:
                ax.text(
                    lbl.x,
                    lbl.y,
                    lbl.text,
                    fontsize=lbl.font_size,
                    fontweight="bold" if lbl.bold else "normal",
                    fontstyle="italic" if lbl.italic else "normal",
                    color=lbl.color,
                )

            if req.view_limits and len(req.view_limits) == 4:
                ax.set_xlim(req.view_limits[0], req.view_limits[1])
                ax.set_ylim(req.view_limits[2], req.view_limits[3])
            else:
                ax.set_xlim(-rmax_all * 1.15, rmax_all * 1.15)
                ax.set_ylim(-rmax_all * 1.15, rmax_all * 1.15)
            ax.set_aspect("equal")
            ax.set_xlabel(r"$X\ [\mathrm{mm}]$")
            ax.set_ylabel(r"$Y\ [\mathrm{mm}]$")
        else:
            # R-Z (also used as clean vector projection fallback for 3D)
            for v in volumes:
                color = self._resolve_color(v, req)
                if color is None:
                    continue
                hatch = self._resolve_hatch(v, req)
                vol_alpha = 0.75 * self._resolve_opacity(v, req)
                rect = Rectangle(
                    (v.zmin, v.rmin),
                    v.zmax - v.zmin,
                    v.rmax - v.rmin,
                    facecolor=color,
                    edgecolor="#0E2942",
                    linewidth=0.5,
                    alpha=vol_alpha,
                    hatch=hatch,
                )
                ax.add_patch(rect)
                if req.drawing.symmetry == "full":
                    rect_neg = Rectangle(
                        (v.zmin, -v.rmax),
                        v.zmax - v.zmin,
                        v.rmax - v.rmin,
                        facecolor=color,
                        edgecolor="#0E2942",
                        linewidth=0.5,
                        alpha=vol_alpha,
                        hatch=hatch,
                    )
                    ax.add_patch(rect_neg)
                legend_handles.setdefault(v.group, Rectangle((0, 0), 1, 1, facecolor=color))

            if req.show_dimensions:
                ax.annotate(
                    "",
                    xy=(zmax_all * 1.04, rmax_all),
                    xytext=(zmax_all * 1.04, 0.0),
                    arrowprops={"arrowstyle": "<->", "color": "#0E2942", "lw": 1.1},
                )
                ax.text(
                    zmax_all * 1.06,
                    rmax_all * 0.5,
                    rf"$R_{{\max}} = {rmax_all:.0f}\ \mathrm{{mm}}$",
                    va="center",
                    fontsize=9,
                    color="#0E2942",
                )
                ax.annotate(
                    "",
                    xy=(zmax_all, rmax_all * 1.06),
                    xytext=(-zmax_all, rmax_all * 1.06),
                    arrowprops={"arrowstyle": "<->", "color": "#0E2942", "lw": 1.1},
                )
                ax.text(
                    0.0,
                    rmax_all * 1.09,
                    rf"$L_Z = {2.0 * zmax_all:.0f}\ \mathrm{{mm}}$",
                    ha="center",
                    fontsize=9,
                    color="#0E2942",
                )

            for lbl in req.drawing.labels:
                ax.text(
                    lbl.x,
                    lbl.y,
                    lbl.text,
                    fontsize=lbl.font_size,
                    fontweight="bold" if lbl.bold else "normal",
                    fontstyle="italic" if lbl.italic else "normal",
                    color=lbl.color,
                )

            if req.view_limits and len(req.view_limits) == 4:
                ax.set_xlim(req.view_limits[0], req.view_limits[1])
                ax.set_ylim(req.view_limits[2], req.view_limits[3])
            else:
                x_lo = 0.0 if req.drawing.symmetry == "quadrant" else -zmax_all * 1.18
                y_lo = -rmax_all * 1.18 if req.drawing.symmetry == "full" else 0.0
                ax.set_xlim(x_lo, zmax_all * 1.25)
                ax.set_ylim(y_lo, rmax_all * 1.18)
            ax.set_aspect("equal")
            ax.set_xlabel(r"$Z\ [\mathrm{mm}]$")
            ax.set_ylabel(r"$R\ [\mathrm{mm}]$")

        if req.show_legend and legend_handles:
            ax.legend(
                legend_handles.values(),
                legend_handles.keys(),
                loc="upper right",
                frameon=True,
                fontsize=8,
            )
        ax.grid(True, linestyle="--", alpha=0.25)
        return fig

    def _build_3d_vector_figure(
        self,
        req: ExportRequest,
        volumes: List[VolumeBounds],
        detector_name: str,
        figsize: Tuple[float, float],
    ):
        """Builds a 100% vector 3D projection (Poly3DCollection) matching the Three.js camera."""
        fig = plt.figure(figsize=figsize)
        ax = fig.add_subplot(111, projection="3d")
        title = req.title or f"{detector_name} — 3D View"
        ax.set_title(title, fontsize=13, fontweight="bold", color="#0E2942", pad=8)

        wedge_rad = math.radians(max(15.0, min(360.0, req.drawing.wedge_deg)))
        rot_z = math.radians(req.drawing.camera_3d.rotation_z_deg)
        n_seg = 24
        phis = [rot_z + wedge_rad * k / n_seg for k in range(n_seg + 1)]

        legend_handles: Dict[str, Rectangle] = {}
        max_extent = 1000.0

        for v in sorted(volumes, key=lambda x: x.rmax):
            if v.is_solenoid and not req.drawing.show_solenoid:
                continue
            color = self._resolve_color(v, req)
            if color is None or v.rmax <= v.rmin:
                continue
            z0 = max(0.0, v.zmin) if req.drawing.axial_cut else v.zmin
            z1 = v.zmax
            if z1 <= z0:
                continue

            max_extent = max(max_extent, v.rmax, abs(z0), abs(z1))
            def _pt(x: float, y: float, z: float) -> Tuple[float, float, float]:
                # Map Three.js Y-up (x, y, z) -> Matplotlib Z-up (x, -z, y) preserving handedness
                return (x, -z, y)

            polys = []
            for k in range(n_seg):
                c0, s0 = math.cos(phis[k]), math.sin(phis[k])
                c1, s1 = math.cos(phis[k + 1]), math.sin(phis[k + 1])
                # Outer wall
                polys.append([
                    _pt(v.rmax * c0, v.rmax * s0, z0),
                    _pt(v.rmax * c1, v.rmax * s1, z0),
                    _pt(v.rmax * c1, v.rmax * s1, z1),
                    _pt(v.rmax * c0, v.rmax * s0, z1),
                ])
                # Front & back annular endcaps
                polys.append([
                    _pt(v.rmin * c0, v.rmin * s0, z1),
                    _pt(v.rmax * c0, v.rmax * s0, z1),
                    _pt(v.rmax * c1, v.rmax * s1, z1),
                    _pt(v.rmin * c1, v.rmin * s1, z1),
                ])
                polys.append([
                    _pt(v.rmin * c0, v.rmin * s0, z0),
                    _pt(v.rmax * c0, v.rmax * s0, z0),
                    _pt(v.rmax * c1, v.rmax * s1, z0),
                    _pt(v.rmin * c1, v.rmin * s1, z0),
                ])
            if wedge_rad < math.radians(359.5):
                for phi_cut in (phis[0], phis[-1]):
                    cc, ss = math.cos(phi_cut), math.sin(phi_cut)
                    polys.append([
                        _pt(v.rmin * cc, v.rmin * ss, z0),
                        _pt(v.rmax * cc, v.rmax * ss, z0),
                        _pt(v.rmax * cc, v.rmax * ss, z1),
                        _pt(v.rmin * cc, v.rmin * ss, z1),
                    ])

            vol_alpha = max(0.15, self._resolve_opacity(v, req))
            coll = Poly3DCollection(
                polys,
                facecolors=color,
                edgecolors="#0E2942",
                linewidths=0.18,
                alpha=vol_alpha,
            )
            ax.add_collection3d(coll)
            legend_handles.setdefault(v.group, Rectangle((0, 0), 1, 1, facecolor=color))

        # Match Three.js Y-up camera in Matplotlib Z-up frame (x, -z, y)
        eye = req.drawing.camera_3d.eye
        ctr = req.drawing.camera_3d.center
        dx = float(eye.get("x", 8500.0)) - float(ctr.get("x", 0.0))
        dy = float(eye.get("y", 6500.0)) - float(ctr.get("y", 0.0))
        dz = float(eye.get("z", 9500.0)) - float(ctr.get("z", 0.0))
        elev = math.degrees(math.atan2(dy, max(1e-6, math.hypot(dx, dz))))
        azim = math.degrees(math.atan2(-dz, dx))
        ax.view_init(elev=elev, azim=azim)

        lim = max_extent * 1.05
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_zlim(-lim, lim)
        ax.set_box_aspect((1.0, 1.0, 1.0))
        ax.axis("off")

        if req.show_legend and legend_handles:
            ax.legend(
                legend_handles.values(),
                legend_handles.keys(),
                loc="upper right",
                frameon=True,
                fontsize=8,
            )
        return fig
