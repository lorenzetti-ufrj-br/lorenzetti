"""Domain layer for Lorenzetti GeoView (pure Pydantic models and palettes, zero I/O)."""

from visualizer.domain.geometry import VolumeBounds, SubsystemGroup, classify_volume_group
from visualizer.domain.drawing import (
    ColorTheme,
    LabelItem,
    DimensionItem,
    Camera3DConfig,
    DrawingConfig,
    ExportRequest,
)
from visualizer.domain.event import EventCell, EventSeed, EventPayload
from visualizer.domain.palettes import COLOR_PRESETS, get_preset_colors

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
