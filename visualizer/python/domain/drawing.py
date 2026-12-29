"""Pure drawing, theme, camera, and export domain models."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ColorTheme(BaseModel):
    """Color, pattern, opacity, and visibility configuration shared across all dashboard pages."""

    preset: str = "atlas_classic"
    group_colors: Dict[str, str] = Field(default_factory=dict)
    volume_colors: Dict[str, str] = Field(default_factory=dict)
    volume_patterns: Dict[str, str] = Field(default_factory=dict)
    group_opacities: Dict[str, float] = Field(default_factory=dict)
    volume_opacities: Dict[str, float] = Field(default_factory=dict)
    hidden_groups: List[str] = Field(default_factory=list)
    hidden_volumes: List[str] = Field(default_factory=list)


class LabelItem(BaseModel):
    """Draggable/editable text annotation on 2D plots (supports LaTeX $...$)."""

    id: str
    text: str
    x: float
    y: float
    ax: float = 0.0
    ay: float = -24.0
    font_size: int = 12
    color: str = "#0E2942"
    bold: bool = True
    italic: bool = False
    show_arrow: bool = True


class DimensionItem(BaseModel):
    """Engineering dimension callout (e.g., R_max, L_Z) rendered with LaTeX."""

    id: str
    label: str
    x0: float
    y0: float
    x1: float
    y1: float
    offset: float = 150.0


class Camera3DConfig(BaseModel):
    """Captured 3D camera state for 1:1 vector PDF export."""

    eye: Dict[str, float] = Field(default_factory=lambda: {"x": 8500.0, "y": 6500.0, "z": 9500.0})
    up: Dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 1.0, "z": 0.0})
    center: Dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0, "z": 0.0})
    rotation_z_deg: float = 0.0


class DrawingConfig(BaseModel):
    """Complete drawing state for 2D/3D rendering and layout persistence."""

    view: Literal["rz", "xy", "3d"] = "rz"
    symmetry: Literal["quadrant", "upper_half", "full"] = "upper_half"
    z_slice: float = 0.0
    wedge_deg: float = 270.0
    axial_cut: bool = False
    opacity: float = 1.0
    show_grid: bool = True
    show_cell_grid: bool = False
    show_eta_rays: bool = True
    show_solenoid: bool = True
    show_dimensions: bool = True
    show_event: bool = True
    energy_scale: Literal["log", "linear"] = "log"
    min_energy_mev: float = 50.0
    colormap: str = "Inferno"
    labels: List[LabelItem] = Field(default_factory=list)
    dimensions: List[DimensionItem] = Field(default_factory=list)
    camera_3d: Camera3DConfig = Field(default_factory=Camera3DConfig)


class ExportRequest(BaseModel):
    """Vector export request payload for PDF/SVG/PNG generation."""

    view: Literal["rz", "xy", "3d", "report"] = "rz"
    fmt: Literal["pdf", "svg", "png"] = "pdf"
    dpi: int = 600
    page_size: Literal["a4_landscape", "a4_portrait", "slide_16_9", "article_col", "square", "custom"] = "a4_landscape"
    custom_width_in: Optional[float] = None
    custom_height_in: Optional[float] = None
    transparent_bg: bool = False
    show_title: bool = True
    show_axes: bool = True
    show_grid: bool = True
    show_legend: bool = True
    show_dimensions: bool = True
    show_event: bool = True
    title: Optional[str] = None
    event_idx: Optional[int] = None
    snapshot_3d_b64: Optional[str] = None
    view_limits: Optional[List[float]] = None
    theme: ColorTheme = Field(default_factory=ColorTheme)
    drawing: DrawingConfig = Field(default_factory=DrawingConfig)
