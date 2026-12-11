"""
scene_2d.py - Computes initial non-overlapping 2D labels and dimensional callouts
for longitudinal (R-Z) and transverse (X-Y) technical drawings.
"""

from typing import Any, Dict, List, Literal
import math
from visualizer.core.models import DimensionItem, DrawingConfig, LabelItem


def build_default_2d_config(
    geometry: Dict[str, Any],
    view: Literal["rz", "xy"] = "rz",
    z_slice_mm: float = 0.0,
) -> DrawingConfig:
    """Builds a DrawingConfig with clean initial label and dimension positions."""
    volumes = geometry.get("volumes", [])
    labels: List[LabelItem] = []
    dimensions: List[DimensionItem] = []

    if view == "rz":
        # Pick representative non-B-side volumes for cleaner default labeling
        candidates = [v for v in volumes if not v["name"].endswith("::B")]
        candidates.sort(key=lambda v: (v["bounds"]["rmin"], v["bounds"]["zmin"]))

        max_r = max((v["bounds"]["rmax"] for v in volumes), default=4500.0)
        max_z = max((abs(v["bounds"]["zmax"]) for v in volumes), default=6500.0)

        # Distribute labels neatly along the top margin without overlap
        n_cand = max(1, len(candidates))
        for idx, vol in enumerate(candidates):
            b = vol["bounds"]
            anchor_z = 0.5 * (b["zmin"] + b["zmax"])
            anchor_r = 0.5 * (b["rmin"] + b["rmax"])
            frac = (idx + 0.5) / n_cand
            lbl_z = -0.85 * max_z + frac * (1.70 * max_z)
            lbl_r = max_r * (1.10 + 0.09 * (idx % 2))
            labels.append(
                LabelItem(
                    id=f"lbl_{idx}",
                    text=vol["name"],
                    volume_name=vol["name"],
                    anchor_x=round(anchor_z, 1),
                    anchor_y=round(anchor_r, 1),
                    x=round(lbl_z, 1),
                    y=round(lbl_r, 1),
                    fontsize=8.5,
                    show_leader=True,
                    visible=vol["group"] in ("EMB", "TILE", "EMEC", "HEC", "FCAL", "Solenoid"),
                )
            )

        # Add overall R and Z envelope dimensions
        dimensions.append(
            DimensionItem(
                id="dim_max_r",
                kind="radial",
                x1=round(-max_z * 1.06, 1),
                y1=0.0,
                x2=round(-max_z * 1.06, 1),
                y2=round(max_r, 1),
                text=f"R_max = {max_r:.0f} mm",
                text_x=round(-max_z * 1.12, 1),
                text_y=round(max_r * 0.5, 1),
                visible=True,
            )
        )
        dimensions.append(
            DimensionItem(
                id="dim_max_z",
                kind="longitudinal",
                x1=round(-max_z, 1),
                y1=round(-max_r * 0.14, 1),
                x2=round(max_z, 1),
                y2=round(-max_r * 0.14, 1),
                text=f"L_Z = {2.0 * max_z:.0f} mm",
                text_x=0.0,
                text_y=round(-max_r * 0.22, 1),
                visible=True,
            )
        )
    else:
        # Transverse X-Y view at z_slice_mm
        intersecting = [
            v for v in volumes
            if v["bounds"]["zmin"] <= z_slice_mm <= v["bounds"]["zmax"]
        ]
        intersecting.sort(key=lambda v: v["bounds"]["rmin"])
        max_r = max((v["bounds"]["rmax"] for v in intersecting), default=4500.0)
        n_int = max(1, len(intersecting))
        for idx, vol in enumerate(intersecting):
            b = vol["bounds"]
            r_mid = 0.5 * (b["rmin"] + b["rmax"])
            angle = math.radians(20.0 + idx * (320.0 / n_int))
            ax = r_mid * math.cos(angle)
            ay = r_mid * math.sin(angle)
            lx = (max_r * 1.18) * math.cos(angle)
            ly = (max_r * 1.18) * math.sin(angle)
            labels.append(
                LabelItem(
                    id=f"lbl_xy_{idx}",
                    text=vol["name"],
                    volume_name=vol["name"],
                    anchor_x=round(ax, 1),
                    anchor_y=round(ay, 1),
                    x=round(lx, 1),
                    y=round(ly, 1),
                    fontsize=8.5,
                    show_leader=True,
                    visible=True,
                )
            )
        dimensions.append(
            DimensionItem(
                id="dim_xy_r",
                kind="radial",
                x1=0.0,
                y1=0.0,
                x2=round(max_r, 1),
                y2=0.0,
                text=f"R = {max_r:.0f} mm",
                text_x=round(max_r * 0.5, 1),
                text_y=round(-max_r * 0.08, 1),
                visible=True,
            )
        )

    return DrawingConfig(
        view=view,
        z_slice_mm=z_slice_mm,
        labels=labels,
        dimensions=dimensions,
    )
