"""Unit tests for Lorenzetti GeoView Clean Architecture (domain + application + vector export)."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(_ROOT, "visualizer/python"))
# Allow importing as `visualizer.*` without requiring CMake install
import types
if "visualizer" not in sys.modules:
    pkg = types.ModuleType("visualizer")
    pkg.__path__ = [os.path.join(_ROOT, "visualizer/python")]
    sys.modules["visualizer"] = pkg

from visualizer.domain import (
    ColorTheme,
    DrawingConfig,
    ExportRequest,
    classify_volume_group,
    get_preset_colors,
)
from visualizer.application import DrawingService, ExportService, GeometryService


class TestGeoViewCleanArchitecture(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.geo_path = Path(self.tmpdir.name) / "galtic_test.json"
        self.geo_path.write_text(
            json.dumps(
                {
                    "detector": "GALTIC",
                    "version": 1,
                    "volumes": [
                        {"name": "Solenoid", "rmin": 1150, "rmax": 1250, "zmin": -2600, "zmax": 2600},
                        {"name": "EMB_1", "rmin": 1400, "rmax": 1700, "zmin": -3000, "zmax": 3000},
                        {"name": "TILE_1", "rmin": 2280, "rmax": 3860, "zmin": -4100, "zmax": 4100},
                        {"name": "FCAL_1", "rmin": 80, "rmax": 450, "zmin": 4600, "zmax": 5100},
                    ],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_classify_volume_group(self):
        self.assertEqual(classify_volume_group("EMB_PS"), "EMB")
        self.assertEqual(classify_volume_group("TILE_Ext"), "TILE")
        self.assertEqual(classify_volume_group("SolenoidCoil"), "Solenoid")
        self.assertEqual(classify_volume_group("FCAL_1"), "FCAL")

    def test_geometry_service_loads_and_groups(self):
        svc = GeometryService(str(self.geo_path))
        self.assertEqual(svc.detector_name, "GALTIC")
        self.assertEqual(len(svc.volumes()), 4)
        group_names = {g.name for g in svc.groups()}
        self.assertEqual(group_names, {"Solenoid", "EMB", "TILE", "FCAL"})
        summary = svc.summary()
        self.assertEqual(summary["rmax_mm"], 3860.0)
        self.assertEqual(summary["lz_mm"], 10200.0)

    def test_drawing_service_labels_and_persistence(self):
        geo = GeometryService(str(self.geo_path))
        draw = DrawingService(layout_dir=os.path.join(self.tmpdir.name, "layouts"))
        labels = draw.default_labels(geo.volumes())
        dims = draw.default_dimensions(geo.volumes())
        self.assertEqual(len(labels), 4)
        self.assertEqual(len(dims), 2)

        cfg = DrawingConfig(symmetry="quadrant", labels=labels, dimensions=dims)
        draw.save_layout("my_layout", cfg)
        loaded = draw.load_layout("my_layout")
        self.assertEqual(loaded.symmetry, "quadrant")
        self.assertEqual(len(loaded.labels), 4)

    def test_vector_export_pdf_and_svg(self):
        geo = GeometryService(str(self.geo_path))
        exp = ExportService()

        pdf_bytes, mime = exp.export_bytes(
            ExportRequest(view="rz", fmt="pdf", theme=ColorTheme(preset="paper_clean")),
            geo.volumes(),
            geo.detector_name,
        )
        self.assertEqual(mime, "application/pdf")
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        report_bytes, mime_rep = exp.export_bytes(
            ExportRequest(view="report", fmt="pdf"),
            geo.volumes(),
            geo.detector_name,
        )
        self.assertEqual(mime_rep, "application/pdf")
        self.assertTrue(report_bytes.startswith(b"%PDF"))

        svg_bytes, mime_svg = exp.export_bytes(
            ExportRequest(view="xy", fmt="svg"),
            geo.volumes(),
            geo.detector_name,
        )
        self.assertEqual(mime_svg, "image/svg+xml")
        self.assertIn(b"<svg", svg_bytes)


if __name__ == "__main__":
    unittest.main()
