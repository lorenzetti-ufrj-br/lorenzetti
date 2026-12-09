"""
models.py - Pydantic data contracts and schemas for Lorenzetti Visualizer.
Provides typed configuration models for volumetric slices, technical cuts,
dimension labeling, and layer display attributes.
"""

from __future__ import annotations
from typing import Annotated, Any, Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field


class SliceConfig(BaseModel):
    """Configuration for spatial and angular cut planes in 3D visualization."""
    z_min: Annotated[float, Field(default=-6500.0, description="Minimum Z boundary in mm")] = -6500.0
    z_max: Annotated[float, Field(default=6500.0, description="Maximum Z boundary in mm")] = 6500.0
    r_min: Annotated[float, Field(default=0.0, ge=0.0, description="Minimum R boundary in mm")] = 0.0
    r_max: Annotated[float, Field(default=5000.0, ge=0.0, description="Maximum R boundary in mm")] = 5000.0
    phi_min: Annotated[float, Field(default=0.0, ge=0.0, le=360.0, description="Starting phi angle in degrees")] = 0.0
    phi_max: Annotated[float, Field(default=360.0, ge=0.0, le=360.0, description="Ending phi angle in degrees")] = 360.0
    eta_min: Annotated[float, Field(default=-4.9, description="Minimum pseudorapidity eta")] = -4.9
    eta_max: Annotated[float, Field(default=4.9, description="Maximum pseudorapidity eta")] = 4.9


class LayerDisplayConfig(BaseModel):
    """Visual rendering attributes for a specific sampling layer or volume."""
    name: str
    visible: bool = True
    color: str = "#6495ED"
    opacity: Annotated[float, Field(default=0.7, ge=0.0, le=1.0)] = 0.7
    show_cells: bool = True
    show_dimension_labels: bool = True


class TechnicalCutConfig(BaseModel):
    """Parameters for high-precision 2D technical cross-sections (Matplotlib)."""
    view: Literal["rz", "rphi"] = "rz"
    symmetric_r: bool = True
    show_cells: bool = True
    show_dimension_labels: bool = True
    dimension_unit: Literal["m", "mm"] = "m"
    phi_slice_angle: float = 0.0
    z_slice_plane: float = 0.0
    selected_layers: Optional[List[str]] = None
    dpi: int = 300
    figsize: Tuple[float, float] = (14.0, 8.0)


class VolumeInfo(BaseModel):
    """Summary of a physical detector volume for tree presentation."""
    name: str
    category: str
    material: str
    r_min: float
    r_max: float
    z_min: float
    z_max: float
    delta_eta: Optional[float] = None
    delta_phi: Optional[float] = None
    eta_min: Optional[float] = None
    eta_max: Optional[float] = None
    nof_layers: Optional[int] = None


class DetectorGeometryMetadata(BaseModel):
    """Metadata and volume hierarchy tree for the loaded detector geometry."""
    detector: str
    version: str
    num_volumes: int
    categories: Dict[str, List[VolumeInfo]]
    raw_data: Optional[Dict[str, Any]] = None
