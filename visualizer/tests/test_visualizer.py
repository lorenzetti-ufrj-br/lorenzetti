"""
test_visualizer.py - Unit tests for visualizer core models, color palettes,
2D/3D vector PDF/SVG export, and FastAPI routes.
"""

import os
import sys
import tempfile
import unittest

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
for p in [_ROOT, os.path.join(_ROOT, "build/python")]:
    if p not in sys.path:
        sys.path.insert(0, p)

from visualizer import (
    Camera3DConfig,
    ColorTheme,
    DimensionItem,
    DrawingConfig,
    LabelItem,
    VectorPdfExporter,
    export_vector_pdf,
    load_geometry,
    resolve_volume_color,
)
from visualizer.viewer.scene_2d import build_default_2d_config


_GALTIC_JSON = os.path.join(_ROOT, "build/data/GALTIC/galtic_v1_geometry.json")
_ATLAS_JSON = os.path.join(_ROOT, "build/data/ATLAS/atlas_geometry.json")


class TestVisualizer(unittest.TestCase):
    """Tests for the standalone visualizer package."""

    def test_color_resolution_priority(self) -> None:
        theme = ColorTheme(
            preset="paper_clean",
            groups={"TILE": "#123456"},
            volumes={"Tile::Bar0": "#abcdef"},
        )
        self.assertEqual(resolve_volume_color("Tile::Bar0", "TILE", theme), "#abcdef")
        self.assertEqual(resolve_volume_color("Tile::Bar1", "TILE", theme), "#123456")
        self.assertEqual(resolve_volume_color("LAr::EMB1", "EMB", theme), "#1b9e77")

    @unittest.skipUnless(os.path.isfile(_GALTIC_JSON), "galtic_v1_geometry.json not found")
    def test_load_geometry_and_default_2d_scenes(self) -> None:
        geom = load_geometry(_GALTIC_JSON)
        self.assertIn("Solenoid", geom["groups"])
        self.assertIn("TILE", geom["groups"])
        self.assertIn("EMB", geom["groups"])

        cfg_rz = build_default_2d_config(geom, view="rz")
        self.assertEqual(cfg_rz.view, "rz")
        self.assertGreater(len(cfg_rz.labels), 5)
        self.assertGreaterEqual(len(cfg_rz.dimensions), 2)

        cfg_xy = build_default_2d_config(geom, view="xy", z_slice_mm=0.0)
        self.assertEqual(cfg_xy.view, "xy")
        self.assertGreater(len(cfg_xy.labels), 3)

    @unittest.skipUnless(os.path.isfile(_GALTIC_JSON), "galtic_v1_geometry.json not found")
    def test_export_rz_xy_and_3d_vector_pdf(self) -> None:
        geom = load_geometry(_GALTIC_JSON)
        exporter = VectorPdfExporter(geom)

        with tempfile.TemporaryDirectory() as tmpdir:
            # 1. R-Z with custom group color and custom draggable label
            cfg_rz = build_default_2d_config(geom, view="rz")
            cfg_rz.colors.groups["TILE"] = "#ff0055"
            cfg_rz.labels.append(
                LabelItem(id="custom", text="Custom Solenoid", anchor_x=0.0, anchor_y=1225.0, x=800.0, y=5000.0)
            )
            out_rz = os.path.join(tmpdir, "galtic_rz.pdf")
            exporter.export(cfg_rz, out_rz)
            self.assertTrue(os.path.isfile(out_rz))
            self.assertGreater(os.path.getsize(out_rz), 5000)

            # 2. X-Y transverse
            cfg_xy = build_default_2d_config(geom, view="xy", z_slice_mm=0.0)
            out_xy = os.path.join(tmpdir, "galtic_xy.svg")
            cfg_xy.output_format = "svg"
            exporter.export(cfg_xy, out_xy)
            self.assertTrue(os.path.isfile(out_xy))
            self.assertGreater(os.path.getsize(out_xy), 5000)

            # 3. 3D vector projection from custom camera
            cfg_3d = DrawingConfig(
                view="3d",
                camera_3d=Camera3DConfig(position=(9000.0, 4000.0, 8000.0), wedge_angle=240.0),
                output_format="pdf",
            )
            out_3d = os.path.join(tmpdir, "galtic_3d.pdf")
            exporter.export(cfg_3d, out_3d)
            self.assertTrue(os.path.isfile(out_3d))
            self.assertGreater(os.path.getsize(out_3d), 5000)

    @unittest.skipUnless(os.path.isfile(_ATLAS_JSON), "atlas_geometry.json not found")
    def test_atlas_export_convenience(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_pdf = os.path.join(tmpdir, "atlas_rz.pdf")
            export_vector_pdf(_ATLAS_JSON, out_pdf, view="rz")
            self.assertTrue(os.path.isfile(out_pdf))
            self.assertGreater(os.path.getsize(out_pdf), 5000)


if __name__ == "__main__":
    unittest.main()
