"""
test_geo_kernel.py - Unit test suite for GeoKernel primitives, factory, and visualizer.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
for p in [_ROOT, os.path.join(_ROOT, "kernel/GeoKernel/python"), os.path.join(_ROOT, "geometry"), os.path.join(_ROOT, "build/python")]:
    if p not in sys.path:
        sys.path.insert(0, p)

if "ROOT" not in sys.modules:
    try:
        import ROOT
    except ImportError:
        sys.modules["ROOT"] = MagicMock()

from CaloCell.CaloDefs import CaloSampling, Detector
from GaugiKernel.DataPath import get_data_file, get_data_root, get_package_data_dir
from magfield import MagFieldFlags, MagFieldMode
from GeoKernel import (
    Plates,
    ProductionCuts,
    ReadoutSegment,
    CaloSamplingLayer,
    DeadMaterialVolume,
    DetectorType,
    DetectorFlags,
    DetectorConstructionCfg,
    get_available_detectors,
    get_data_dir,
)

try:
    from GALTIC import DetectorConstruction as GalticDetectorConstruction
except ImportError:
    GalticDetectorConstruction = None


class TestGeoKernelPrimitives(unittest.TestCase):
    """Tests GeoKernel core data structures."""

    def setUp(self):
        DetectorFlags.reset()
        MagFieldFlags.reset()

    def test_plates_enum(self):
        self.assertEqual(int(Plates.Horizontal), 0)
        self.assertEqual(int(Plates.Vertical), 1)
        self.assertEqual(int(Plates.Polycone), 2)

    def test_production_cuts_serialization(self):
        cuts = ProductionCuts(ElectronCut=0.7, PositronCut=0.7, GammaCut=0.5, ProtonCut=0.5)
        d = cuts.to_dict()
        self.assertEqual(d["electron"], 0.7)
        self.assertEqual(d["gamma"], 0.5)
        self.assertEqual(d["proton"], 0.5)

        restored = ProductionCuts.from_dict(d)
        self.assertEqual(restored.ElectronCut, 0.7)
        self.assertEqual(restored.GammaCut, 0.5)
        self.assertEqual(restored.ProtonCut, 0.5)

    def test_readout_segment_serialization(self):
        seg = ReadoutSegment(
            Segment=1,
            CollectionKey="Collection_EMEC1_1A",
            DeltaEta=0.025,
            DeltaPhi=0.025,
            EtaMin=1.80,
            EtaMax=2.00,
            Noise=26.0,
            ShaperFile="pulseLar.dat",
            PhiShift=0.0,
        )
        d = seg.to_dict()
        self.assertEqual(d["segment"], 1)
        self.assertEqual(d["eta_min"], 1.80)
        self.assertEqual(d["eta_max"], 2.00)

        restored = ReadoutSegment.from_dict(d)
        self.assertEqual(restored.Segment, 1)
        self.assertEqual(restored.EtaMin, 1.80)
        self.assertEqual(restored.EtaMax, 2.00)
        self.assertEqual(restored.Noise, 26.0)

    def test_calo_sampling_layer_serialization_and_bins(self):
        layer = CaloSamplingLayer(
            Name="TestLayer",
            CollectionKey="Collection_Test",
            Sampling=CaloSampling.EMB1,
            Detector=Detector.TTEM,
            RMin=1500.0,
            RMax=1596.0,
            ZSize=6330.0,
            NofLayers=16,
            AbsorberThickness=1.51,
            GapThickness=4.49,
            AbsorberMaterial="G4_Pb",
            GapMaterial="liquidArgon",
            Plates=Plates.Horizontal,
            DeltaEta=0.025,
            DeltaPhi=0.09817477,
            Noise=40.0,
            ShaperFile="pulseLar.dat",
            OFWeightsEnergy=[0.1, 0.2, 0.3, 0.2, 0.2],
            OFWeightsTime=[0.0, 0.1, 0.0, -0.1, 0.0],
        )
        d = layer.to_dict()
        self.assertEqual(d["name"], "TestLayer")
        self.assertEqual(d["plates"], "Horizontal")
        self.assertEqual(d["geometry"]["rmin"], 1500.0)
        self.assertEqual(d["geometry"]["rmax"], 1596.0)
        self.assertEqual(d["materials"]["absorber"], "G4_Pb")
        self.assertEqual(d["readout"]["sampling"], str(int(CaloSampling.EMB1)))
        self.assertEqual(d["readout"]["shaper"], "pulseLar.dat")

        # Computed readout bins & bounds
        self.assertAlmostEqual(layer.ZMin, -3165.0)
        self.assertAlmostEqual(layer.ZMax, 3165.0)
        self.assertGreater(len(layer.EtaBins), 10)
        self.assertGreater(len(layer.PhiBins), 10)

        restored = CaloSamplingLayer.from_dict(d)
        self.assertEqual(restored.Name, "TestLayer")
        self.assertEqual(restored.Sampling, int(CaloSampling.EMB1))
        self.assertEqual(restored.r_min, 1500.0)
        self.assertEqual(restored.r_max, 1596.0)
        self.assertEqual(len(restored.readout_segments), 1)
        self.assertEqual(len(restored.OFWeightsEnergy), 5)

    def test_calo_sampling_layer_thickness_validation(self):
        """Verifies radial thickness mismatch raises ValueError."""
        with self.assertRaises(ValueError):
            CaloSamplingLayer(
                Name="BadEMB1",
                CollectionKey="Collection_BadEMB1",
                Sampling=CaloSampling.EMB1,
                Detector=Detector.TTEM,
                RMin=1500.0,
                RMax=1575.0,
                ZSize=6330.0,
                NofLayers=16,
                AbsorberThickness=1.53,
                GapThickness=4.50,
                Plates=Plates.Horizontal,
            )

    def test_dead_material_volume_serialization(self):
        dm = DeadMaterialVolume(
            Name="DM::Solenoid",
            AbsorberMaterial="G4_Al",
            RMin=1200.0,
            RMax=1250.0,
            ZSize=5300.0,
            MagneticField={
                "type": "SOLENOID",
                "bz": 2.0,
                "field_r_max": 4500.0,
                "field_z_max": 6500.0,
            },
        )
        d = dm.to_dict()
        self.assertEqual(d["name"], "DM::Solenoid")
        self.assertEqual(d["geometry"]["rmin"], 1200.0)
        self.assertEqual(d["magnetic_field"]["type"], "SOLENOID")
        self.assertAlmostEqual(d["magnetic_field"]["bz"], 2.0)

        restored = DeadMaterialVolume.from_dict(d)
        self.assertEqual(restored.Name, "DM::Solenoid")
        self.assertEqual(restored.r_min, 1200.0)
        self.assertIsNotNone(restored.MagneticField)
        self.assertEqual(restored.MagneticField["type"], "SOLENOID")
        self.assertAlmostEqual(restored.MagneticField["bz"], 2.0)

    def test_detector_type_enum_and_flags(self):
        self.assertEqual(DetectorFlags.Detector, DetectorType.GALTIC)
        self.assertEqual(DetectorFlags.Version, 3)
        detectors = get_available_detectors()
        self.assertIn(DetectorType.GALTIC, detectors)
        self.assertIn(DetectorType.ATLAS, detectors)

        self.assertEqual(DetectorType.fromstring("galtic"), DetectorType.GALTIC)
        self.assertEqual(DetectorType.fromstring("ATLAS"), DetectorType.ATLAS)
        with self.assertRaises(ValueError):
            DetectorType.fromstring("v2")

        DetectorFlags.Detector = DetectorType.ATLAS
        DetectorFlags.Version = 2
        self.assertEqual(DetectorFlags.to_dict(), {"Detector": "ATLAS", "Version": 2})
        DetectorFlags.reset()
        self.assertEqual(DetectorFlags.Detector, DetectorType.GALTIC)
        self.assertEqual(DetectorFlags.Version, 3)

    def test_construct_galtic_versions(self):
        """Constructs GALTIC Version=1 and Version=2 via DetectorType enum."""
        if GalticDetectorConstruction is not None:
            det1 = DetectorConstructionCfg("TestGalticV1", Detector=DetectorType.GALTIC, Version=1)
            self.assertIsInstance(det1, GalticDetectorConstruction)
            self.assertEqual(det1.Version, 1)

            det2 = DetectorConstructionCfg("TestGalticV2", Detector=DetectorType.GALTIC, Version=2)
            self.assertIsInstance(det2, GalticDetectorConstruction)
            self.assertEqual(det2.Version, 2)

            det3 = DetectorConstructionCfg("TestGalticV3", Detector=DetectorType.GALTIC, Version=3)
            self.assertIsInstance(det3, GalticDetectorConstruction)
            self.assertEqual(det3.Version, 3)

    def test_magfield_flag_propagation(self):
        """Verifies MagFieldFlags.Enable propagates to GALTIC and ATLAS_MAP is rejected."""
        if GalticDetectorConstruction is not None:
            MagFieldFlags.Enable = True
            det = DetectorConstructionCfg(
                Name="TestGalticMagField",
                Detector=DetectorType.GALTIC,
                Version=2,
                CutOnPhi=True,
                CheckOverlaps=False,
            )
            self.assertIsInstance(det, GalticDetectorConstruction)
            self.assertTrue(det.EnableMagneticField)
            self.assertFalse(det.CheckOverlaps)

            MagFieldFlags.Mode = MagFieldMode.ATLAS_MAP
            with self.assertRaises(ValueError):
                DetectorConstructionCfg(
                    Name="TestGalticBadMode",
                    Detector=DetectorType.GALTIC,
                    Version=2,
                )

    def test_invalid_detector_and_version_rejected(self):
        """Verifies that legacy strings ('v1', 'v2') and non-integer versions are rejected."""
        with self.assertRaises(ValueError):
            DetectorConstructionCfg("TestBadDet", Detector="v1")
        with self.assertRaises(ValueError):
            DetectorConstructionCfg("TestBadDet2", Detector="v2")
        with self.assertRaises(ValueError):
            DetectorConstructionCfg("TestStrVer", Detector=DetectorType.GALTIC, Version="v2")
        with self.assertRaises(ValueError):
            DetectorConstructionCfg("TestBoolVer", Detector=DetectorType.GALTIC, Version=True)
        with self.assertRaises(ValueError):
            DetectorConstructionCfg("TestOutOfRangeVer", Detector=DetectorType.GALTIC, Version=99)

    def test_construct_atlas_versions(self):
        """Constructs ATLAS Version=1 via DetectorType enum and rejects unsupported versions."""
        try:
            import ATLAS
            det1 = DetectorConstructionCfg("TestAtlasV1", Detector=DetectorType.ATLAS, Version=1)
            self.assertIsInstance(det1, ATLAS.DetectorConstruction)
            with self.assertRaises(ValueError):
                DetectorConstructionCfg("TestAtlasV2", Detector=DetectorType.ATLAS, Version=2)
        except ImportError:
            pass

    def test_data_dir_and_data_path(self):
        d = get_data_dir()
        self.assertTrue(os.path.isdir(d))
        self.assertTrue(os.path.exists(os.path.join(d, "pulseLar.dat")))
        self.assertTrue(os.path.exists(os.path.join(d, "pulseTile.dat")))
        self.assertTrue(get_package_data_dir("GALTIC").startswith(get_data_root()))
        self.assertTrue(os.path.isfile(get_data_file(Package="GALTIC", Filename="pulseLar.dat")))


if __name__ == "__main__":
    unittest.main()
