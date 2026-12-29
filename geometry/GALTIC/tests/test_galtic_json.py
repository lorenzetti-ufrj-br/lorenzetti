"""
Unit tests for GALTIC file-driven geometry, strict electronics/OF validation,
GalticCfg_v1/v2 registries, JSON round-trip serialization, and C++ Geant4 construction.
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
import GALTIC.Layer as galtic_layer_mod
from GALTIC import (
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
    GalticCfg_v1,
    GalticCfg_v2,
)


class TestGalticGeometry(unittest.TestCase):
    """Test suite for GALTIC file-driven geometry and strict builder validation."""

    def test_no_default_of_weight_constants_in_layer(self) -> None:
        """Ensures hardcoded LAR_OF_WEIGHTS_* and TILE_OF_WEIGHTS_* defaults are removed."""
        for attr in (
            "LAR_OF_WEIGHTS_ENERGY",
            "LAR_OF_WEIGHTS_TIME",
            "TILE_OF_WEIGHTS_ENERGY",
            "TILE_OF_WEIGHTS_TIME",
        ):
            self.assertFalse(hasattr(galtic_layer_mod, attr), f"{attr} should be removed from GALTIC.Layer")

    def test_layer_builders_require_explicit_electronics(self) -> None:
        """Tests fluent builders with explicit electronics and validates rejection when missing/mismatched."""
        lar = (
            LArBarrelBuilder(Name="EMB1", Sampling=CaloSampling.EMB1)
            .radii(RMin=1500.0, RMax=1596.48)
            .z_length(ZSize=3000.0)
            .segmentation(NofLayers=16, AbsorberThickness=1.53, GapThickness=4.50)
            .granularity(DeltaEta=0.003125, DeltaPhi=0.02454)
            .electronics(
                Noise=40.0,
                ShaperFile="pulse_lar.dat",
                NSamples=5,
                BunchIdStart=-21,
                BunchIdEnd=3,
                StartSamplingBC=-2,
                OFWeightsEnergy=[0.1, 0.2, 0.4, 0.2, 0.1],
                OFWeightsTime=[0.0, -1.0, 0.0, 1.0, 0.0],
            )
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

        # Missing electronics must raise ValueError
        with self.assertRaises(ValueError):
            (
                LArBarrelBuilder(Name="BadEMB", Sampling=CaloSampling.EMB1)
                .radii(RMin=1500.0, RMax=1596.48)
                .z_length(ZSize=3000.0)
                .segmentation(NofLayers=16, AbsorberThickness=1.53, GapThickness=4.50)
                .build()
            )

        # Mismatched OF weight vector length must raise ValueError
        with self.assertRaises(ValueError):
            (
                TileCalBuilder(Name="BadTile", Sampling=CaloSampling.TileCal1)
                .radii(RMin=2280.0, RMax=2600.0)
                .length_and_center(ZSize=2600.0, ZCenter=0.0)
                .segmentation(NofLayers=2, AbsorberThickness=128.0, GapThickness=32.0)
                .electronics(
                    Noise=25.0,
                    ShaperFile="pulse_tile.dat",
                    NSamples=7,
                    BunchIdStart=-6,
                    BunchIdEnd=4,
                    StartSamplingBC=-3,
                    OFWeightsEnergy=[1.0, 2.0],
                    OFWeightsTime=[1.0, 2.0],
                )
                .build()
            )

        tile = (
            TileCalBuilder(Name="Tile::TileCalExt1::A", Sampling=CaloSampling.TileExt1)
            .radii(RMin=2280.0, RMax=2600.0)
            .length_and_center(ZSize=2600.0, ZCenter=4860.0)
            .segmentation(NofLayers=2, AbsorberThickness=128.0, GapThickness=32.0)
            .granularity(DeltaEta=0.1, DeltaPhi=0.1)
            .electronics(
                Noise=25.0,
                ShaperFile="pulse_tile.dat",
                NSamples=7,
                BunchIdStart=-6,
                BunchIdEnd=4,
                StartSamplingBC=-3,
                OFWeightsEnergy=[0.1, 0.1, 0.2, 0.2, 0.2, 0.1, 0.1],
                OFWeightsTime=[0.0, -1.0, -2.0, 0.0, 2.0, 1.0, 0.0],
            )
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
            .electronics(
                Noise=100.0,
                ShaperFile="pulse_lar.dat",
                NSamples=5,
                BunchIdStart=-21,
                BunchIdEnd=3,
                StartSamplingBC=-2,
                OFWeightsEnergy=[0.1, 0.2, 0.4, 0.2, 0.1],
                OFWeightsTime=[0.0, -1.0, 0.0, 1.0, 0.0],
            )
            .build()
        )
        self.assertEqual(hec.Detector, int(Detector.TTHEC))
        self.assertEqual(hec.CollectionKey, "Collection_HEC1_A")

    def test_from_dict_rejects_missing_or_empty_of_weights(self) -> None:
        """Verifies CaloSamplingLayer.from_dict() requires complete OF weights from JSON."""
        sample = GalticCfg_v2.getGalticLArBarrelCfg()[0].to_dict()
        bad_missing = json.loads(json.dumps(sample))
        del bad_missing["readout"]["of_weights_energy"]
        with self.assertRaises(ValueError):
            CaloSamplingLayer.from_dict(bad_missing)

        bad_empty = json.loads(json.dumps(sample))
        bad_empty["readout"]["of_weights_time"] = []
        with self.assertRaises(ValueError):
            CaloSamplingLayer.from_dict(bad_empty)

    def test_detector_construction_missing_file_raises(self) -> None:
        """Verifies DetectorConstruction is strictly file-driven with no silent fallback."""
        with self.assertRaises(FileNotFoundError):
            DetectorConstruction(Name="Missing", Version=1, GeometryFile="/tmp/nonexistent_galtic_geo.json")

    def test_all_samplings_registry(self) -> None:
        """Validates all sampling layers defined in GalticCfg_v1 and GalticCfg_v2."""
        for cfg in (GalticCfg_v1, GalticCfg_v2):
            samplings = cfg.getGalticAllSamplings()
            self.assertEqual(len(samplings), 27)
            sampling_ids = [s.sampling for s in samplings]
            self.assertIn(int(CaloSampling.EMB1), sampling_ids)
            self.assertIn(int(CaloSampling.EMB2), sampling_ids)
            self.assertIn(int(CaloSampling.TileCal1), sampling_ids)
            self.assertIn(int(CaloSampling.EMEC1), sampling_ids)
            self.assertIn(int(CaloSampling.HEC1), sampling_ids)

    def test_detector_construction_v1_and_v2_json_roundtrip(self) -> None:
        """Tests file-driven DetectorConstruction Version=1 and Version=2 JSON save/load and invariants."""
        for version, cfg in ((1, GalticCfg_v1), (2, GalticCfg_v2)):
            # 1. Default file-driven load from build/data/GALTIC/galtic_v{version}_geometry.json
            det_default = DetectorConstruction(Name=f"DefaultGalticV{version}", Version=version)
            self.assertEqual(det_default.Version, version)
            self.assertEqual(len(det_default.samplings), 27)
            self.assertGreater(len(det_default.dead_materials), 0)

            # 2. Programmatic assembly via empty GeometryFile="" + save/load round-trip
            det = DetectorConstruction(Name=f"TestGalticV{version}", Version=version, GeometryFile="")
            self.assertEqual(len(det.samplings), 0)
            for s in cfg.getGalticAllSamplings():
                det.add_layer(s)
            for dm in cfg.getGalticAllDeadMaterials():
                det.add_dead_material(dm)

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

                det_loaded = DetectorConstruction(
                    Name=f"LoadedGalticV{version}",
                    Version=version,
                    GeometryFile=tmp_path,
                )
                self.assertEqual(len(det_loaded.samplings), len(det.samplings))
                self.assertEqual(len(det_loaded.dead_materials), len(det.dead_materials))

                solenoids = [dm for dm in det_loaded.dead_materials if dm.Name == "DM::Solenoid"]
                self.assertEqual(len(solenoids), 1, f"Missing DM::Solenoid in GALTIC v{version}")
                self.assertIsNotNone(solenoids[0].MagneticField)
                self.assertEqual(solenoids[0].MagneticField["type"], "SOLENOID")
                self.assertAlmostEqual(solenoids[0].MagneticField["bz"], 2.0)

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

    def test_readout_segments(self) -> None:
        """Validates multi-segment readout for EMEC and HEC in Version=1."""
        samplings = GalticCfg_v1.getGalticAllSamplings()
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

    @unittest.skipIf(
        not hasattr(ROOT, "GALTIC") or isinstance(ROOT.GALTIC.DetectorConstruction, MagicMock),
        "ROOT C++ library not loaded",
    )
    def test_detector_construction_compile_and_construct_with_g4_air_world(self) -> None:
        """Verifies GALTIC DetectorConstruction compile(), C++ Geant4 Construct (G4_AIR), and volume-bound solenoid field."""
        det = DetectorConstruction(Name="TestCompileConstruct", Version=2, EnableMagneticField=True)
        det.compile()
        pv = det._c_ptr.Construct()
        self.assertIsNotNone(pv)
        self.assertEqual(pv.GetName(), "World")
        self.assertEqual(pv.GetLogicalVolume().GetMaterial().GetName(), "G4_AIR")
        self.assertFalse(hasattr(det._c_ptr, "AddVolume"))
        det._c_ptr.ConstructSDandField()


if __name__ == "__main__":
    unittest.main()
