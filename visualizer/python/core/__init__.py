"""Core domain models, geometry loader, and color palettes."""

from visualizer.core.models import (
    Camera3DConfig,
    ColorTheme,
    DimensionItem,
    DrawingConfig,
    LabelItem,
    SliceConfig,
)
from visualizer.core.color_palettes import COLOR_PRESETS, resolve_volume_color
from visualizer.core.geometry_loader import load_geometry, classify_volume_group
from visualizer.core.event_loader import EventLoader

__all__ = [
    "Camera3DConfig",
    "ColorTheme",
    "DimensionItem",
    "DrawingConfig",
    "LabelItem",
    "SliceConfig",
    "COLOR_PRESETS",
    "resolve_volume_color",
    "load_geometry",
    "classify_volume_group",
    "EventLoader",
]
