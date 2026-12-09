"""
test_visualizer.py - Unit test suite for Lorenzetti visualizer backend,
Pydantic contracts, Matplotlib vector drawings, and Dash/FastAPI integration.
"""

from __future__ import annotations
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
for p in [_ROOT, os.path.join(_ROOT, "kernel/GeoKernel/python"), os.path.join(_ROOT, "build/python")]:
    if p not in sys.path:
        sys.path.insert(0, p)

user_pkgs = os.path.expanduser("~/.lorenzetti-packages")
if os.path.isdir(user_pkgs) and user_pkgs not in sys.path:
    sys.path.insert(0, user_pkgs)

from GeoKernel.visualizer.models import (
    SliceConfig,
    TechnicalCutConfig,
    LayerDisplayConfig,
    VolumeInfo,
    DetectorGeometryMetadata,
)
from GeoKernel.visualizer.VectorPdfExporter import VectorPdfExporter, export_vector_pdf
from GeoKernel.visualizer.api import find_canonical_geometry
from GeoKernel.visualizer.app import create_dash_app
from GeoKernel.visualizer.Server import create_app


class TestVisualizerModels(unittest.TestCase):
    """Verifies Pydantic contracts and data models."""

    def test_slice_config_defaults(self):
        cfg = SliceConfig()
        self.assertEqual(cfg.z_min, -6500.0)
        self.assertEqual(cfg.z_max, 6500.0)
        self.assertEqual(cfg.phi_min, 0.0)
        self.assertEqual(cfg.phi_max, 360.0)

    def test_technical_cut_config_validation(self):
        cfg = TechnicalCutConfig(
            view="rz",
            symmetric_r=True,
            show_cells=True,
            show_dimension_labels=True,
            dimension_unit="mm",
        )
        self.assertEqual(cfg.view, "rz")
        self.assertEqual(cfg.dimension_unit, "mm")
        self.assertTrue(cfg.show_dimension_labels)

    def test_volume_info_model(self):
        v = VolumeInfo(
            name="LAr::EMB1",
            category="ECAL",
            material="G4_Pb",
            r_min=1500.0,
            r_max=1596.0,
            z_min=-3165.0,
            z_max=3165.0,
            delta_eta=0.003125,
            delta_phi=0.0245,
            nof_layers=16,
        )
        self.assertEqual(v.category, "ECAL")
        self.assertEqual(v.r_min, 1500.0)
        self.assertEqual(v.nof_layers, 16)


class TestVectorPdfExporter(unittest.TestCase):
    """Tests technical cross-section rendering and vector PDF / PNG buffers."""

    def setUp(self):
        self.galtic_geo = find_canonical_geometry("GALTIC")
        self.atlas_geo = find_canonical_geometry("ATLAS")
        self.assertTrue(os.path.isfile(self.galtic_geo), f"GALTIC geometry not found: {self.galtic_geo}")

    def test_export_rz_cut_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            pdf_path = tmp.name

        try:
            export_vector_pdf(
                self.galtic_geo,
                pdf_path,
                view="rz",
                show_cells=True,
                show_dimension_labels=True,
            )
            self.assertTrue(os.path.isfile(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 5000)
            with open(pdf_path, "rb") as f:
                header = f.read(5)
                self.assertEqual(header, b"%PDF-")
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)

    def test_export_rphi_cut_to_file(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            pdf_path = tmp.name

        try:
            export_vector_pdf(
                self.galtic_geo,
                pdf_path,
                view="rphi",
                z_plane=0.0,
                show_cells=True,
                show_dimension_labels=True,
            )
            self.assertTrue(os.path.isfile(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 5000)
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)

    def test_memory_buffers_pdf_and_png(self):
        exporter = VectorPdfExporter(self.galtic_geo)
        cfg = TechnicalCutConfig(
            view="rz",
            symmetric_r=True,
            show_cells=True,
            show_dimension_labels=True,
            dimension_unit="m",
            dpi=100,
        )

        pdf_bytes = exporter.export_pdf_bytes(cfg)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

        png_bytes = exporter.export_png_bytes(cfg)
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))

        svg_str = exporter.export_svg_string(cfg)
        self.assertIn("<svg", svg_str)


class TestDashAndFastAPIIntegration(unittest.TestCase):
    """Tests Dash application and unified FastAPI server instantiation."""

    def test_dash_app_instantiation(self):
        app = create_dash_app()
        self.assertIsNotNone(app.layout)
        self.assertIn("Lorenzetti Detector Visualizer", str(app.layout))

    def test_fastapi_app_instantiation(self):
        galtic_geo = find_canonical_geometry("GALTIC")
        app = create_app(galtic_geo)
        self.assertEqual(app.title, "Lorenzetti Detector Visualizer")
        from GeoKernel.visualizer.api import router as api_router
        api_routes = [r.path for r in api_router.routes]
        self.assertIn("/detectors", api_routes)
        self.assertIn("/geometry", api_routes)
        self.assertIn("/cut/preview", api_routes)
        self.assertIn("/cut/export-pdf", api_routes)


if __name__ == "__main__":
    unittest.main()
