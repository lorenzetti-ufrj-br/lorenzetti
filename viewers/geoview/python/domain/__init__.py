"""Domain layer for Lorenzetti GeoView (pure Pydantic models and palettes, zero I/O)."""

from geoview.domain.geometry import VolumeBounds, SubsystemGroup, classify_volume_group
from geoview.domain.drawing import (
    ColorTheme,
    LabelItem,
    DimensionItem,
    Camera3DConfig,
    DrawingConfig,
    ExportRequest,
)
from geoview.domain.event import EventCell, EventSeed, EventPayload
from geoview.domain.palettes import COLOR_PRESETS, get_preset_colors

__all__ = [
    "VolumeBounds",
    "SubsystemGroup",
    "classify_volume_group",
    "ColorTheme",
    "LabelItem",
    "DimensionItem",
    "Camera3DConfig",
    "DrawingConfig",
    "ExportRequest",
    "EventCell",
    "EventSeed",
    "EventPayload",
    "COLOR_PRESETS",
    "get_preset_colors",
]
