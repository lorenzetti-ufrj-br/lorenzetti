"""
visualizer - Interactive 3D WebGL & 2D Technical Drawing Visualizer for Lorenzetti.
"""

from visualizer.core.models import (
    Camera3DConfig,
    ColorTheme,
    DimensionItem,
    DrawingConfig,
    LabelItem,
    SliceConfig,
)
from visualizer.core.geometry_loader import load_geometry, classify_volume_group
from visualizer.core.color_palettes import COLOR_PRESETS, resolve_volume_color
from visualizer.exporter.pdf_exporter import VectorPdfExporter, export_vector_pdf
from visualizer.exporter.cad_reader import CadReader
from visualizer.web_app.server import launch_visualizer, create_app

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
    "VectorPdfExporter",
    "export_vector_pdf",
    "CadReader",
    "launch_visualizer",
    "create_app",
]
