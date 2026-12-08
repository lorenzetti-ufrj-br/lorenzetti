"""
Unit tests for GALTIC geometry builders (Version=1 and Version=2) and JSON round-trip serialization.
"""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
for p in [_ROOT, os.path.join(_ROOT, "geometry"), os.path.join(_ROOT, "geometry/GALTIC/python"), os.path.join(_ROOT, "build/python")]:
    if p not in sys.path:
        sys.path.insert(0, p)

if "ROOT" not in sys.modules:
    try:
        import ROOT
    except ImportError:
        sys.modules["ROOT"] = MagicMock()
else:
    import ROOT

from CaloCell.CaloDefs import CaloSampling, Detector
from GALTIC import (
    GalticDetectorConstruction,
    DetectorConstruction,
    CaloSamplingLayer,
    DeadMaterialVolume,
    Plates,
    ProductionCuts,
    LArBarrelBuilder,
    TileCalBuilder,
    LArEMECBuilder,
    HECBuilder,
    DeadMaterialBuilder,
    getGalticAllSamplings,
    getGalticAllDeadMaterials,
)


class TestGalticGeometry(unittest.TestCase):
    """Test suite for GALTIC parametric geometry components."""

    def test_layer_builders(self):
        """Tests individual fluent builders using CamelCase arguments."""
        lar = (
            LArBarrelBuilder(Name="EMB1", Sampling=CaloSampling.EMB1)
            .radii(RMin=1500.0, RMax=1596.48)
            .z_length(ZSize=3000.0)
            .segmentation(NofLayers=16, AbsorberThickness=1.53, GapThickness=4.50)
            .granularity(DeltaEta=0.003125, DeltaPhi=0.02454)
            .electronics(Noise=40.0, ShaperFile="pulseLar.dat")
            .build()
        )
        self.assertEqual(lar.sampling, int(CaloSampling.EMB1))
        self.assertEqual(lar.Name, "EMB1")
        self.assertEqual(lar.r_min, 1500.0)
        self.assertEqual(lar.r_max, 1596.48)
        self.assertEqual(lar.delta_eta, 0.003125)
        self.assertEqual(lar.plates, Plates.Horizontal)
        self.assertGreater(len(lar.EtaBins), 2)
        self.assertGreater(len(lar.PhiBins), 2)
        self.assertEqual(len(lar.OFWeightsEnergy), 5)

        tile = (
            TileCalBuilder(Name="Tile::TileCalExt1::A", Sampling=CaloSampling.TileExt1)
            .radii(RMin=2280.0, RMax=2600.0)
            .length_and_center(ZSize=2600.0, ZCenter=4860.0)
            .segmentation(NofLayers=2, AbsorberThickness=128.0, GapThickness=32.0)
            .granularity(DeltaEta=0.1, DeltaPhi=0.1)
            .electronics(Noise=25.0, ShaperFile="pulseTile.dat")
            .build()
        )
        self.assertEqual(tile.sampling, int(CaloSampling.TileExt1))
        self.assertEqual(tile.CollectionKey, "Collection_TileCalExt1_A")
        self.assertEqual(tile.plates, Plates.Horizontal)
        self.assertEqual(tile.NSamples, 7)
        self.assertEqual(len(tile.OFWeightsEnergy), 7)

        hec = (
            HECBuilder(Name="LAr::HEC1", Sampling=CaloSampling.HEC1, SideA=True)
            .geometry(RMin=475.0, RMax=2030.0, ZSize=189.0, ZCenter=4371.5)
            .segmentation(NofLayers=9, AbsorberThickness=12.5, GapThickness=8.5)
            .granularity(DeltaEta=0.1, DeltaPhi=0.1)
            .electronics(Noise=100.0, ShaperFile="pulseLar.dat")
            .build()
        )
        self.assertEqual(hec.Detector, int(Detector.TTHEC))
        self.assertEqual(hec.CollectionKey, "Collection_HEC1_A")

    def test_all_samplings_registry(self):
        """Validates all sampling layers defined in GalticCfg (Version=1 default)."""
        samplings = getGalticAllSamplings()
        self.assertGreaterEqual(len(samplings), 20)
        sampling_ids = [s.sampling for s in samplings]
        self.assertIn(int(CaloSampling.EMB1), sampling_ids)
        self.assertIn(int(CaloSampling.EMB2), sampling_ids)
        self.assertIn(int(CaloSampling.TileCal1), sampling_ids)
        self.assertIn(int(CaloSampling.EMEC1), sampling_ids)
        self.assertIn(int(CaloSampling.HEC1), sampling_ids)

    def test_detector_construction_v1_and_v2_json_roundtrip(self):
        """Tests GalticDetectorConstruction Version=1 and Version=2 JSON save/load and audits invariants."""
        for version in (1, 2):
            det = GalticDetectorConstruction(Name=f"TestGalticV{version}", Version=version, GeometryFile="")
            self.assertEqual(det.Version, version)
            self.assertEqual(len(det.samplings), 27)
            self.assertGreater(len(det.dead_materials), 0)

            with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
                tmp_path = tmp.name

            try:
                det.save(tmp_path)
                self.assertTrue(os.path.exists(tmp_path))
                self.assertGreater(os.path.getsize(tmp_path), 1000)

                with open(tmp_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                self.assertEqual(raw["metadata"]["version"], str(version))
                self.assertNotIn("/home/", json.dumps(raw))

                det_loaded = GalticDetectorConstruction(
                    Name=f"LoadedGalticV{version}",
                    Version=version,
                    GeometryFile=tmp_path,
                )
                self.assertEqual(len(det_loaded.samplings), len(det.samplings))
                self.assertEqual(len(det_loaded.dead_materials), len(det.dead_materials))

                all_keys = []
                for s1, s2 in zip(det.samplings, det_loaded.samplings):
                    self.assertEqual(s1.Name, s2.Name)
                    self.assertEqual(s1.sampling, s2.sampling)
                    self.assertAlmostEqual(s1.r_min, s2.r_min)
                    self.assertAlmostEqual(s1.r_max, s2.r_max)
                    self.assertAlmostEqual(s1.delta_eta, s2.delta_eta)
                    self.assertGreater(len(s2.EtaBins), 1)
                    self.assertGreater(len(s2.PhiBins), 1)
                    self.assertGreater(s2.ZMax, s2.ZMin)
                    self.assertEqual(len(s2.OFWeightsEnergy), s2.NSamples)
                    self.assertEqual(len(s2.OFWeightsTime), s2.NSamples)
                    for seg in s2.readout_segments:
                        all_keys.append(seg.CollectionKey)
                self.assertEqual(len(all_keys), len(set(all_keys)), f"Duplicate CollectionKeys in v{version}")
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

    def test_readout_segments(self):
        """Validates multi-segment readout for EMEC and HEC in Version=1."""
        samplings = getGalticAllSamplings()
        emec1_layers = [s for s in samplings if "EMEC1" in s.Name]
        self.assertEqual(len(emec1_layers), 2)
        for emec1 in emec1_layers:
            self.assertEqual(len(emec1.readout_segments), 4)
            d_etas = [seg.delta_eta for seg in emec1.readout_segments]
            self.assertEqual(d_etas, [0.00325, 0.025, 0.006, 0.1])
            self.assertEqual([seg.segment for seg in emec1.readout_segments], [0, 1, 2, 3])

        hec1_layers = [s for s in samplings if "HEC1" in s.Name]
        self.assertEqual(len(hec1_layers), 2)
        for hec1 in hec1_layers:
            self.assertEqual(len(hec1.readout_segments), 2)
            self.assertEqual(hec1.Detector, int(Detector.TTHEC))
            d_etas = [seg.delta_eta for seg in hec1.readout_segments]
            self.assertEqual(d_etas, [0.1, 0.2])

    def test_detector_construction_alias(self):
        """Verifies canonical alias DetectorConstruction."""
        det = DetectorConstruction(Name="TestAlias", Version=2, GeometryFile="")
        self.assertIsInstance(det, GalticDetectorConstruction)
        self.assertEqual(det.Version, 2)

    @unittest.skipIf(isinstance(ROOT.DetectorConstruction_v1, MagicMock), "ROOT C++ library not loaded")
    def test_detector_construction_compile_and_construct(self):
        """Verifies GalticDetectorConstruction compile() and C++ Geant4 Construct without AddVolume."""
        det = GalticDetectorConstruction(Name="TestCompileConstruct", Version=2)
        det.compile()
        pv = det._c_ptr.Construct()
        self.assertIsNotNone(pv)
        self.assertEqual(pv.GetName(), "World")
        self.assertFalse(hasattr(det._c_ptr, "AddVolume"))


if __name__ == "__main__":
    unittest.main()
