"""Color presets for detector subsystems."""

from typing import Dict

COLOR_PRESETS: Dict[str, Dict[str, str]] = {
    "atlas_official": {
        "EMB": "#22C55E",
        "EMEC": "#16A34A",
        "TILE": "#EA580C",
        "HEC": "#D97706",
        "FCAL": "#EAB308",
        "Solenoid": "#0EA5E9",
        "Cryostat": "#94A3B8",
        "Cracks": "#475569",
        "Tracker": "#3B82F6",
        "Other": "#64748B",
    },
    "atlas_classic": {
        "EMB": "#00A3E0",
        "EMEC": "#13B6F0",
        "TILE": "#D64545",
        "HEC": "#F4B740",
        "FCAL": "#7750D8",
        "Solenoid": "#1FA971",
        "Cryostat": "#93A2B2",
        "Cracks": "#495057",
        "Tracker": "#0E2942",
        "Other": "#6C757D",
    },
    "paper_clean": {
        "EMB": "#3B82F6",
        "EMEC": "#60A5FA",
        "TILE": "#EF4444",
        "HEC": "#F59E0B",
        "FCAL": "#8B5CF6",
        "Solenoid": "#10B981",
        "Cryostat": "#CBD5E1",
        "Cracks": "#94A3B8",
        "Tracker": "#334155",
        "Other": "#9CA3AF",
    },
    "grayscale": {
        "EMB": "#495057",
        "EMEC": "#6C757D",
        "TILE": "#212529",
        "HEC": "#343A40",
        "FCAL": "#868E96",
        "Solenoid": "#ADB5BD",
        "Cryostat": "#CED4DA",
        "Cracks": "#DEE2E6",
        "Tracker": "#111827",
        "Other": "#E9ECEF",
    },
    "dark": {
        "EMB": "#38BDF8",
        "EMEC": "#7DD3FC",
        "TILE": "#FB7185",
        "HEC": "#FBBF24",
        "FCAL": "#A78BFA",
        "Solenoid": "#34D399",
        "Cryostat": "#64748B",
        "Cracks": "#475569",
        "Tracker": "#1E293B",
        "Other": "#94A3B8",
    },
}


def get_preset_colors(preset: str) -> Dict[str, str]:
    """Returns a copy of the requested color preset (falls back to atlas_classic)."""
    return dict(COLOR_PRESETS.get(preset, COLOR_PRESETS["atlas_classic"]))
