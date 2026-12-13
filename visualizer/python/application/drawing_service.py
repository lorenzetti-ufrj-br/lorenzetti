"""Drawing layout service: auto-generated labels, dimensions, and persistence."""

from pathlib import Path
from typing import Dict, List
import json

from visualizer.domain.drawing import DimensionItem, DrawingConfig, LabelItem
from visualizer.domain.geometry import VolumeBounds


class DrawingService:
    """Generates default 2D engineering labels/dimensions and persists user layouts."""

    def __init__(self, layout_dir: str = ".geoview_layouts") -> None:
        self._layout_dir = Path(layout_dir)

    def default_labels(self, volumes: List[VolumeBounds]) -> List[LabelItem]:
        """Creates one clean non-overlapping label per subsystem group."""
        seen: Dict[str, VolumeBounds] = {}
        for v in volumes:
            if v.group not in seen or (v.rmax - v.rmin) > (seen[v.group].rmax - seen[v.group].rmin):
                seen[v.group] = v
        labels: List[LabelItem] = []
        for idx, (group, vol) in enumerate(seen.items()):
            z_mid = 0.5 * (vol.zmin + vol.zmax)
            r_mid = 0.5 * (vol.rmin + vol.rmax)
            labels.append(
                LabelItem(
                    id=f"lbl_{group.lower()}",
                    text=group,
                    x=round(z_mid, 1),
                    y=round(r_mid, 1),
                    ax=0.0,
                    ay=-28.0 - (idx % 3) * 14.0,
                )
            )
        return labels

    def default_dimensions(self, volumes: List[VolumeBounds]) -> List[DimensionItem]:
        """Generates R_max and L_Z LaTeX engineering dimensions."""
        if not volumes:
            return []
        rmax = max(v.rmax for v in volumes)
        zmax = max(max(abs(v.zmin), abs(v.zmax)) for v in volumes)
        return [
            DimensionItem(
                id="dim_rmax",
                label=rf"$R_{{\max}} = {rmax:.0f}\ \mathrm{{mm}}$",
                x0=zmax + 250.0,
                y0=0.0,
                x1=zmax + 250.0,
                y1=rmax,
            ),
            DimensionItem(
                id="dim_lz",
                label=rf"$L_Z = {2.0 * zmax:.0f}\ \mathrm{{mm}}$",
                x0=-zmax,
                y0=rmax + 250.0,
                x1=zmax,
                y1=rmax + 250.0,
            ),
        ]

    def save_layout(self, name: str, config: DrawingConfig) -> Path:
        self._layout_dir.mkdir(parents=True, exist_ok=True)
        path = self._layout_dir / f"{name}.json"
        path.write_text(config.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load_layout(self, name: str) -> DrawingConfig:
        path = self._layout_dir / f"{name}.json"
        if not path.is_file():
            return DrawingConfig()
        return DrawingConfig.model_validate(json.loads(path.read_text(encoding="utf-8")))
