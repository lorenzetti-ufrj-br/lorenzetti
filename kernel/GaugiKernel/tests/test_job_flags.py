"""
Unit tests for JobFlags and domain-specific dataclass steering flags.
"""

from dataclasses import dataclass
from typing import Optional
import unittest
import os
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, os.path.join(_ROOT, "build/python"))

try:
    import ROOT
except ImportError:
    import unittest.mock
    sys.modules["ROOT"] = unittest.mock.MagicMock()

from GaugiKernel import JobFlags, ConfigFlags
from G4Kernel import G4Flags
from GeoKernel import DetectorFlags, DetectorType
from magfield import MagFieldFlags, MagFieldMode
from CaloHitBuilder import CaloHitFlags, FreeRunningFlags
from CaloCellBuilder import CaloFlags, CrossTalkFlags, AnomalyFlags
from CaloClusterBuilder import CaloClusterFlags
from RootStreamBuilder import RootStreamESDFlags, RootStreamAODFlags


@dataclass(init=False)
class DummyFlags(JobFlags):
    FlagA: bool = True
    FlagB: str = "default"
    FlagC: Optional[int] = None


class TestJobFlags(unittest.TestCase):
    def setUp(self):
        DummyFlags.reset()
        MagFieldFlags.reset()
        CaloHitFlags.reset()
        FreeRunningFlags.reset()
        CaloFlags.reset()
        RootStreamESDFlags.reset()

    def test_class_level_modification_and_to_dict(self):
        self.assertTrue(DummyFlags.FlagA)
        self.assertEqual(DummyFlags.FlagB, "default")

        # Simulates --pre-init "DummyFlags.FlagA = False; DummyFlags.FlagB = 'custom'"
        DummyFlags.FlagA = False
        DummyFlags.FlagB = "custom"

        d = DummyFlags.to_dict()
        self.assertFalse(d["FlagA"])
        self.assertEqual(d["FlagB"], "custom")
        self.assertIsNone(d["FlagC"])

    def test_instance_inherits_class_modifications(self):
        DummyFlags.FlagA = False
        inst = DummyFlags()
        self.assertFalse(inst.FlagA)
        self.assertEqual(inst.FlagB, "default")
        self.assertFalse(inst.to_dict()["FlagA"])

    def test_instance_explicit_override(self):
        DummyFlags.FlagA = False
        inst = DummyFlags(FlagA=True, FlagB="override")
        self.assertTrue(inst.FlagA)
        self.assertEqual(inst.FlagB, "override")

    def test_reset(self):
        DummyFlags.FlagA = False
        DummyFlags.FlagB = "changed"
        DummyFlags.reset()
        self.assertTrue(DummyFlags.FlagA)
        self.assertEqual(DummyFlags.FlagB, "default")

    def test_json_serialization(self):
        DummyFlags.FlagA = False
        json_str = DummyFlags.to_json()
        self.assertIn('"FlagA": false', json_str)

        DummyFlags.reset()
        DummyFlags.from_json('{"FlagA": false, "FlagB": "from_json"}')
        self.assertFalse(DummyFlags.FlagA)
        self.assertEqual(DummyFlags.FlagB, "from_json")

    def test_from_dict(self):
        inst = DummyFlags.from_dict({"FlagA": False, "FlagB": "dict_val", "UnknownKey": 123})
        self.assertFalse(inst.FlagA)
        self.assertEqual(inst.FlagB, "dict_val")
        self.assertFalse(hasattr(inst, "UnknownKey"))


class TestCaloHitAndFreeRunningFlags(unittest.TestCase):
    def setUp(self):
        CaloHitFlags.reset()
        FreeRunningFlags.reset()

    def test_calo_hit_flags_defaults(self):
        CaloHitFlags.apply_defaults(Detector=DetectorType.ATLAS)
        self.assertTrue(CaloHitFlags.ActiveEnergyOnly)
        self.assertTrue(CaloHitFlags.DoBirksLaw)
        self.assertTrue(CaloHitFlags.DoTofCorrection)
        self.assertTrue(CaloHitFlags.DoTileDualReadout)

        CaloHitFlags.reset()
        CaloHitFlags.apply_defaults(Detector=DetectorType.GALTIC)
        self.assertFalse(CaloHitFlags.ActiveEnergyOnly)
        self.assertFalse(CaloHitFlags.DoBirksLaw)
        self.assertFalse(CaloHitFlags.DoTofCorrection)
        self.assertFalse(CaloHitFlags.DoTileDualReadout)

    def test_g4_flags_defaults(self):
        G4Flags.reset()
        G4Flags.apply_defaults(Detector=DetectorType.GALTIC)
        self.assertEqual(G4Flags.PhysicsList, "FTFP_BERT")
        self.assertEqual(G4Flags.NeutronTimeCut, 200.0)
        self.assertTrue(G4Flags.KillNeutrinos)
        self.assertTrue(G4Flags.KillLowEnergyPhotons)
        self.assertTrue(G4Flags.NeutronRussianRoulette)
        self.assertFalse(G4Flags.PhotonRussianRoulette)
        self.assertEqual(G4Flags.MaxTrackSteps, 1000000)
        self.assertEqual(G4Flags.PrintSteps, 100)

        G4Flags.reset()
        G4Flags.apply_defaults(Detector=DetectorType.ATLAS)
        self.assertEqual(G4Flags.NeutronTimeCut, 150.0)
        self.assertTrue(G4Flags.KillNeutrinos)
        self.assertTrue(G4Flags.KillLowEnergyPhotons)
        self.assertTrue(G4Flags.NeutronRussianRoulette)
        self.assertTrue(G4Flags.PhotonRussianRoulette)
        self.assertEqual(G4Flags.MaxTrackSteps, 1000000)
        self.assertEqual(G4Flags.PrintSteps, 100)
        G4Flags.reset()

    def test_free_running_flags_paths(self):
        FreeRunningFlags.apply_defaults(Detector=DetectorType.ATLAS)
        self.assertIn("emec_tables_atlas_p2_run4_01_01_00.csv", FreeRunningFlags.EmecTables)


class TestMagFieldFlags(unittest.TestCase):
    def setUp(self):
        MagFieldFlags.reset()

    def tearDown(self):
        MagFieldFlags.reset()

    def test_defaults_by_detector(self):
        MagFieldFlags.apply_defaults(Detector=DetectorType.ATLAS)
        self.assertTrue(MagFieldFlags.Enable)
        self.assertEqual(MagFieldFlags.Mode, MagFieldMode.SOLENOID)

        MagFieldFlags.reset()
        MagFieldFlags.apply_defaults(Detector=DetectorType.GALTIC)
        self.assertTrue(MagFieldFlags.Enable)
        self.assertEqual(MagFieldFlags.Mode, MagFieldMode.SOLENOID)

    def test_explicit_enable_and_override_retained(self):
        MagFieldFlags.Enable = True
        MagFieldFlags.FieldBz = 3.8
        MagFieldFlags.apply_defaults(Detector=DetectorType.GALTIC)
        self.assertTrue(MagFieldFlags.Enable)
        self.assertEqual(MagFieldFlags.Mode, MagFieldMode.SOLENOID)
        self.assertEqual(MagFieldFlags.FieldBz, 3.8)

    def test_atlas_map_mode_and_invalid_rejected(self):
        self.assertEqual(MagFieldMode.fromstring("atlas_map"), MagFieldMode.ATLAS_MAP)
        with self.assertRaises(ValueError):
            MagFieldMode.fromstring("UNIFORM")


class TestDetectorFlags(unittest.TestCase):
    def test_detector_flags_default_v1(self):
        DetectorFlags.reset()
        self.assertEqual(DetectorFlags.Detector, DetectorType.GALTIC)
        self.assertEqual(DetectorFlags.Version, 1)
        DetectorFlags.Detector = DetectorType.ATLAS
        DetectorFlags.Version = 2
        self.assertEqual(DetectorFlags.to_dict(), {"Detector": "ATLAS", "Version": 2})
        DetectorFlags.reset()
        self.assertEqual(DetectorFlags.Detector, DetectorType.GALTIC)
        self.assertEqual(DetectorFlags.Version, 1)


class TestReconstructionFlags(unittest.TestCase):
    def test_calo_flags(self):
        CaloFlags.reset()
        self.assertFalse(CaloFlags.DoCrossTalk)
        CaloFlags.DoCrossTalk = True
        self.assertTrue(CaloFlags.to_dict()["DoCrossTalk"])

    def test_root_stream_flags(self):
        RootStreamESDFlags.reset()
        self.assertFalse(RootStreamESDFlags.SaveAllCells)
        RootStreamESDFlags.SaveAllCells = True
        self.assertTrue(RootStreamESDFlags.to_dict()["SaveAllCells"])


class TestConfigFlags(unittest.TestCase):
    def setUp(self):
        ConfigFlags.reset_all()

    def tearDown(self):
        ConfigFlags.reset_all()

    def test_auto_registration_and_identity(self):
        registered = ConfigFlags.registered()
        for name in ("DummyFlags", "G4Flags", "DetectorFlags", "MagFieldFlags", "CaloFlags"):
            self.assertIn(name, registered)
        self.assertIs(ConfigFlags.CaloFlags, CaloFlags)
        self.assertIs(ConfigFlags.G4Flags, G4Flags)
        self.assertIs(ConfigFlags.DummyFlags, DummyFlags)

    def test_bidirectional_sync(self):
        CaloFlags.DoCrossTalk = True
        self.assertTrue(ConfigFlags.CaloFlags.DoCrossTalk)

        ConfigFlags.CaloFlags.DoCrossTalk = False
        self.assertFalse(CaloFlags.DoCrossTalk)

    def test_to_dict_and_from_dict(self):
        DummyFlags.FlagA = False
        DummyFlags.FlagB = "from_config"
        snapshot = ConfigFlags.to_dict()
        self.assertIn("DummyFlags", snapshot)
        self.assertFalse(snapshot["DummyFlags"]["FlagA"])
        self.assertEqual(snapshot["DummyFlags"]["FlagB"], "from_config")
        # JSON round-trip check
        self.assertIn('"DummyFlags"', ConfigFlags.to_json())

        ConfigFlags.reset_all()
        self.assertTrue(DummyFlags.FlagA)
        self.assertEqual(DummyFlags.FlagB, "default")

        ConfigFlags.from_dict(snapshot)
        self.assertFalse(DummyFlags.FlagA)
        self.assertEqual(DummyFlags.FlagB, "from_config")

    def test_unknown_flag_raises_attribute_error(self):
        with self.assertRaises(AttributeError):
            _ = ConfigFlags.NonExistentFlags

    def test_default_factory_fields(self):
        # Ensure default_factory fields (e.g. RootStreamAODFlags.CustomRingsShiftEta) serialize cleanly
        snapshot = ConfigFlags.to_dict()
        self.assertIn("RootStreamAODFlags", snapshot)
        self.assertEqual(snapshot["RootStreamAODFlags"]["CustomRingsShiftEta"], [0])
        self.assertEqual(snapshot["RootStreamAODFlags"]["CustomRingsShiftPhi"], [0])

        ConfigFlags.from_dict({"RootStreamAODFlags": {"CustomRingsShiftEta": [-1, 1]}})
        self.assertEqual(RootStreamAODFlags.CustomRingsShiftEta, [-1, 1])

        ConfigFlags.reset_all()
        self.assertEqual(RootStreamAODFlags.CustomRingsShiftEta, [0])


if __name__ == "__main__":
    unittest.main()
