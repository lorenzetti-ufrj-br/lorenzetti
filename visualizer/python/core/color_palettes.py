"""
color_palettes.py - Subsystem color presets and resolution hierarchy (volume > group > preset).
"""

from typing import Dict, Optional
from visualizer.core.models import ColorTheme

COLOR_PRESETS: Dict[str, Dict[str, str]] = {
    "atlas_classic": {
        "EMB": "#2b8cbe",
        "EMEC": "#00a6a6",
        "TILE": "#e66101",
        "HEC": "#c51b8a",
        "FCAL": "#7b3294",
        "Solenoid": "#f1c40f",
        "Cryostat": "#95a5a6",
        "Cracks": "#7f8c8d",
        "Other": "#607d8b",
    },
    "paper_clean": {
        "EMB": "#1b9e77",
        "EMEC": "#66a61e",
        "TILE": "#d95f02",
        "HEC": "#e7298a",
        "FCAL": "#7570b3",
        "Solenoid": "#e6ab02",
        "Cryostat": "#b3b3b3",
        "Cracks": "#8c8c8c",
        "Other": "#666666",
    },
    "grayscale": {
        "EMB": "#404040",
        "EMEC": "#595959",
        "TILE": "#737373",
        "HEC": "#8c8c8c",
        "FCAL": "#262626",
        "Solenoid": "#a6a6a6",
        "Cryostat": "#cccccc",
        "Cracks": "#d9d9d9",
        "Other": "#999999",
    },
    "dark": {
        "EMB": "#38bdf8",
        "EMEC": "#2dd4bf",
        "TILE": "#fb923c",
        "HEC": "#f472b6",
        "FCAL": "#a78bfa",
        "Solenoid": "#facc15",
        "Cryostat": "#94a3b8",
        "Cracks": "#64748b",
        "Other": "#cbd5e1",
    },
}


def resolve_volume_color(
    volume_name: str,
    group_name: str,
    theme: Optional[ColorTheme] = None,
) -> str:
    """Resolves color with priority: volume override > group override > preset."""
    if theme is None:
        return COLOR_PRESETS["atlas_classic"].get(group_name, "#607d8b")
    if volume_name in theme.volumes:
        return theme.volumes[volume_name]
    if group_name in theme.groups:
        return theme.groups[group_name]
    preset = COLOR_PRESETS.get(theme.preset, COLOR_PRESETS["atlas_classic"])
    return preset.get(group_name, "#607d8b")
