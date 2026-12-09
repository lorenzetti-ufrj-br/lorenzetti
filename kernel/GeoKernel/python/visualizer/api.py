"""
api.py - FastAPI router providing high-performance REST endpoints for geometry,
mesh generation, technical cut preview, and vector PDF streaming.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
import base64
import json
import os
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

try:
    from visualizer.models import (
        DetectorGeometryMetadata,
        SliceConfig,
        TechnicalCutConfig,
        VolumeInfo,
    )
    from visualizer.VectorPdfExporter import VectorPdfExporter
except ImportError:
    from GeoKernel.visualizer.models import (
        DetectorGeometryMetadata,
        SliceConfig,
        TechnicalCutConfig,
        VolumeInfo,
    )
    from GeoKernel.visualizer.VectorPdfExporter import VectorPdfExporter

router = APIRouter()


class CutPreviewRequest(BaseModel):
    """Payload for generating 2D technical cut preview."""
    geometry_file: str
    config: TechnicalCutConfig


class CutExportRequest(BaseModel):
    """Payload for exporting vector PDF technical cut."""
    geometry_file: str
    config: TechnicalCutConfig


def find_canonical_geometry(detector: str = "GALTIC") -> str:
    """Finds canonical geometry JSON file for the requested detector."""
    det_lower = detector.lower()
    filename = "atlas_geometry.json" if "atlas" in det_lower else "galtic_geometry.json"
    subfolder = "ATLAS" if "atlas" in det_lower else "GALTIC"

    candidates = [
        os.path.join(os.environ.get("LORENZETTI_GEOMETRY_DATA_DIR", ""), filename),
        os.path.join(os.environ.get("LORENZETTI_GEOMETRY_DATA_DIR", ""), subfolder, filename),
        str(Path(__file__).resolve().parents[4] / "geometry" / subfolder / "data" / filename),
        str(Path(__file__).resolve().parents[4] / "build" / "python" / "data" / filename),
        str(Path.cwd() / "geometry" / subfolder / "data" / filename),
        str(Path.cwd() / "build" / "python" / "data" / filename),
        f"/home/joao.pinto/git_repos/lorenzetti/geometry/{subfolder}/data/{filename}",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return os.path.abspath(c)
    return ""


@router.get("/detectors")
async def list_detectors() -> Dict[str, Any]:
    """Returns the list of registered detector configurations and discovered files."""
    detectors = {
        "GALTIC": {
            "name": "GALTIC (General Argon Liquid & Tile Integrated Calorimeter)",
            "file": find_canonical_geometry("GALTIC"),
        },
        "ATLAS_V2": {
            "name": "ATLAS v2 (Modern Declarative Architecture)",
            "file": find_canonical_geometry("ATLAS"),
        },
        "ATLAS_V1": {
            "name": "ATLAS v1 (Imperative GeoModel Architecture)",
            "file": find_canonical_geometry("ATLAS"),
        },
    }
    return {"detectors": detectors}


@router.get("/geometry", response_model=DetectorGeometryMetadata)
async def get_geometry(
    detector: str = Query(default="GALTIC", description="Detector identifier"),
    file: Optional[str] = Query(default=None, description="Explicit file path"),
) -> DetectorGeometryMetadata:
    """Loads and categorizes detector geometry volumes into a structured hierarchy."""
    geo_path = file if file and os.path.isfile(file) else find_canonical_geometry(detector)
    if not geo_path or not os.path.isfile(geo_path):
        raise HTTPException(status_code=404, detail=f"Geometry file not found for '{detector}'.")

    try:
        with open(geo_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse geometry file: {e}")

    categories: Dict[str, List[VolumeInfo]] = {
        "ECAL": [],
        "HCAL": [],
        "FCAL": [],
        "DeadMaterials": [],
        "Cryostats": [],
    }

    volumes = raw.get("volumes", [])
    for v in volumes:
        name = v.get("name", "Unknown")
        geom = v.get("geometry", {})
        mat = v.get("materials", {}).get("absorber", "Unknown")
        readout = v.get("readout")

        # Classification
        if "EMB" in name or "EMEC" in name or "PSB" in name or "PSE" in name:
            cat = "ECAL"
        elif "Tile" in name or "HEC" in name:
            cat = "HCAL"
        elif "FCAL" in name:
            cat = "FCAL"
        elif "Cryo" in name:
            cat = "Cryostats"
        else:
            cat = "DeadMaterials"

        rmin = geom.get("rmin", 0.0)
        rmax = geom.get("rmax", 0.0)
        z_size = geom.get("z_size", 0.0)
        z_center = geom.get("center", [0.0, 0.0, 0.0])[2]
        zmin = z_center - z_size / 2.0
        zmax = z_center + z_size / 2.0

        v_info = VolumeInfo(
            name=name,
            category=cat,
            material=mat,
            r_min=rmin,
            r_max=rmax,
            z_min=zmin,
            z_max=zmax,
            delta_eta=readout.get("delta_eta") if readout else None,
            delta_phi=readout.get("delta_phi") if readout else None,
            nof_layers=v.get("layers", {}).get("nof_layers") if "layers" in v else None,
        )
        categories[cat].append(v_info)

    return DetectorGeometryMetadata(
        detector=raw.get("metadata", {}).get("detector", detector),
        version=raw.get("metadata", {}).get("version", "1.0"),
        num_volumes=len(volumes),
        categories=categories,
        raw_data=raw,
    )


@router.post("/cut/preview")
async def cut_preview(req: CutPreviewRequest) -> Dict[str, Any]:
    """Renders 2D cut technical drawing and returns both SVG and base64 PNG preview."""
    if not os.path.isfile(req.geometry_file):
        raise HTTPException(status_code=404, detail="Specified geometry file does not exist.")

    exporter = VectorPdfExporter(req.geometry_file)
    png_bytes = exporter.export_png_bytes(req.config)
    b64_png = base64.b64encode(png_bytes).decode("utf-8")
    data_uri = f"data:image/png;base64,{b64_png}"

    return {
        "status": "ok",
        "view": req.config.view,
        "data_uri": data_uri,
    }


@router.post("/cut/export-pdf")
async def cut_export_pdf(req: CutExportRequest) -> Response:
    """Generates and streams a 100% vector technical PDF download."""
    if not os.path.isfile(req.geometry_file):
        raise HTTPException(status_code=404, detail="Specified geometry file does not exist.")

    exporter = VectorPdfExporter(req.geometry_file)
    pdf_bytes = exporter.export_pdf_bytes(req.config)

    view_name = req.config.view.upper()
    filename = f"lorenzetti_{view_name}_cut.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Length": str(len(pdf_bytes)),
        },
    )


@router.post("/mesh/3d")
async def get_3d_mesh(
    geometry_file: str,
    slices: SliceConfig,
) -> Dict[str, Any]:
    """Computes sliced cylindrical meshes for 3D WebGL / Three.js display."""
    if not os.path.isfile(geometry_file):
        raise HTTPException(status_code=404, detail="Geometry file not found.")

    with open(geometry_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    volumes = data.get("volumes", [])
    active_meshes = []

    for v in volumes:
        name = v.get("name", "Unknown")
        geom = v.get("geometry", {})
        rmin = geom.get("rmin", 0.0)
        rmax = geom.get("rmax", 0.0)
        z_size = geom.get("z_size", 0.0)
        center = geom.get("center", [0.0, 0.0, 0.0])
        zmin = center[2] - z_size / 2.0
        zmax = center[2] + z_size / 2.0

        # Filter by slices
        if zmax < slices.z_min or zmin > slices.z_max:
            continue
        if rmax < slices.r_min or rmin > slices.r_max:
            continue

        active_meshes.append({
            "name": name,
            "rmin": max(rmin, slices.r_min),
            "rmax": min(rmax, slices.r_max),
            "zmin": max(zmin, slices.z_min),
            "zmax": min(zmax, slices.z_max),
            "phi_start": slices.phi_min,
            "phi_length": slices.phi_max - slices.phi_min,
            "readout": v.get("readout"),
        })

    return {
        "status": "ok",
        "count": len(active_meshes),
        "meshes": active_meshes,
    }
