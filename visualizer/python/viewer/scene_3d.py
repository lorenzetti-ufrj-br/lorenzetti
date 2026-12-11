"""
scene_3d.py - Prepares geometry metadata and color assignments for the Three.js 3D viewer.
"""

from typing import Any, Dict, Optional
from visualizer.core.color_palettes import COLOR_PRESETS, resolve_volume_color
from visualizer.core.models import ColorTheme


def build_3d_scene_payload(
    geometry: Dict[str, Any],
    theme: Optional[ColorTheme] = None,
) -> Dict[str, Any]:
    """Returns enriched geometry JSON ready for Three.js consumption."""
    active_theme = theme or ColorTheme()
    volumes_out = []
    for vol in geometry.get("volumes", []):
        v = dict(vol)
        grp = v.get("group", "Other")
        v["resolved_color"] = resolve_volume_color(v["name"], grp, active_theme)
        volumes_out.append(v)

    return {
        "metadata": geometry.get("metadata", {}),
        "groups": geometry.get("groups", {}),
        "presets": COLOR_PRESETS,
        "volumes": volumes_out,
    }
