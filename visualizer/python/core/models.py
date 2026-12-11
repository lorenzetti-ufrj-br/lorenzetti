"""
models.py - Pydantic v2 contracts shared across FastAPI, Dash, Frontend, and PDF Exporter.
"""

from typing import Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field


class ColorTheme(BaseModel):
    """Color customization by subsystem group and individual volume."""

    preset: str = "atlas_classic"
    groups: Dict[str, str] = Field(default_factory=dict)
    volumes: Dict[str, str] = Field(default_factory=dict)
    opacities: Dict[str, float] = Field(default_factory=dict)


class LabelItem(BaseModel):
    """Editable, draggable text annotation with optional leader line."""

    id: str
    text: str
    volume_name: Optional[str] = None
    anchor_x: float = 0.0
    anchor_y: float = 0.0
    x: float = 0.0
    y: float = 0.0
    fontsize: float = 9.5
    color: str = "#111827"
    bold: bool = False
    rotation: float = 0.0
    show_leader: bool = True
    visible: bool = True


class DimensionItem(BaseModel):
    """Editable, draggable dimensional callout (radial, longitudinal, or free)."""

    id: str
    kind: Literal["radial", "longitudinal", "free"] = "radial"
    x1: float
    y1: float
    x2: float
    y2: float
    text: str
    text_x: float
    text_y: float
    fontsize: float = 8.5
    color: str = "#1f2937"
    visible: bool = True


class Camera3DConfig(BaseModel):
    """Exact 3D camera state captured from Three.js for 1:1 vector PDF export."""

    position: Tuple[float, float, float] = (8500.0, 5200.0, 9500.0)
    target: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    up: Tuple[float, float, float] = (0.0, 1.0, 0.0)
    fov: float = 45.0
    wedge_angle: float = 270.0
    axial_cut: bool = False
    global_opacity: float = 0.85


class SliceConfig(BaseModel):
    """Slice configuration for 2D projections."""

    view: Literal["rz", "xy"] = "rz"
    z_slice_mm: float = 0.0
    symmetry: Literal["quadrant", "upper_half", "full"] = "upper_half"


class DrawingConfig(BaseModel):
    """Unified drawing configuration for 3D, 2D R-Z, 2D X-Y, and vector export."""

    view: Literal["3d", "rz", "xy"] = "rz"
    symmetry: Literal["quadrant", "upper_half", "full"] = "upper_half"
    z_slice_mm: float = 0.0
    camera_3d: Optional[Camera3DConfig] = None
    figsize: Tuple[float, float] = (14.0, 8.0)
    background: Literal["white", "transparent", "dark"] = "white"
    show_eta_rays: bool = True
    eta_values: List[float] = Field(default_factory=lambda: [0.0, 0.8, 1.4, 2.5, 3.2, 4.9])
    show_cells: bool = False
    show_legend: bool = True
    show_magfield: bool = True
    event_index: Optional[int] = None
    min_energy_mev: float = 50.0
    energy_scale: Literal["log", "linear"] = "log"
    colors: ColorTheme = Field(default_factory=ColorTheme)
    hidden_volumes: List[str] = Field(default_factory=list)
    labels: List[LabelItem] = Field(default_factory=list)
    dimensions: List[DimensionItem] = Field(default_factory=list)
    output_format: Literal["pdf", "svg", "png"] = "pdf"
