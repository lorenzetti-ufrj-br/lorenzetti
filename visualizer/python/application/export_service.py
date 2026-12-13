"""Vector PDF/SVG/PNG export service using Matplotlib Agg backend."""

from io import BytesIO
from typing import Dict, List, Optional, Tuple
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Wedge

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
        fig = self._build_figure(view, req, volumes, detector_name, figsize, event)
        dpi = 600 if req.fmt == "png" else 300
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
                    alpha=0.75,
                )
                ax.add_patch(ring)
                legend_handles.setdefault(v.group, Rectangle((0, 0), 1, 1, facecolor=color))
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
                rect = Rectangle(
                    (v.zmin, v.rmin),
                    v.zmax - v.zmin,
                    v.rmax - v.rmin,
                    facecolor=color,
                    edgecolor="#0E2942",
                    linewidth=0.5,
                    alpha=0.75,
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
                        alpha=0.75,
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
