import unittest
import ROOT
from GaugiKernel import LoggingLevel
from CaloHitBuilder.CaloHitFlags import CaloHitFlags, FreeRunningFlags
from AtlasCaloHitTools import (
    validate_atlas_hit_flags,
    TileBoxCellToolCfg,
    TileDualReadoutSplitToolCfg,
    LArAccordionToolCfg,
    LArEmecChargeCollectionToolCfg,
)


class TestAtlasFlagsValidation(unittest.TestCase):
    """Unit tests for flag defaulting and consistency validation in AtlasCaloHitTools."""

    @classmethod
    def setUpClass(cls):
        ROOT.gROOT.SetBatch(True)
        ROOT.gSystem.Load("liblorenzetti")

    def setUp(self):
        # Reset flags to safe standard state before each test
        CaloHitFlags.ActiveEnergyOnly = True
        CaloHitFlags.DoBirksLaw = True
        CaloHitFlags.DoTofCorrection = True
        CaloHitFlags.DoTileDualReadout = True
        CaloHitFlags.TilePmtSplit = "ushape"
        FreeRunningFlags.Enable = False
        FreeRunningFlags.AtlasFormat = False
        FreeRunningFlags.KeepHits = False
        FreeRunningFlags.NoBinning = False
        FreeRunningFlags.DoEmecChargeCollection = False
        FreeRunningFlags.EmecTables = ""
        FreeRunningFlags.EmecFieldMap = ""
        FreeRunningFlags.EmecHVMap = ""

    def test_valid_flags_pass(self):
        """Standard valid flags should pass validation without error."""
        try:
            validate_atlas_hit_flags()
        except Exception as e:
            self.fail(f"validate_atlas_hit_flags raised unexpected exception: {e}")

    def test_freerunning_prerequisite_atlas_format(self):
        """AtlasFormat without FreeRunningHits should raise ValueError."""
        FreeRunningFlags.AtlasFormat = True
        with self.assertRaises(ValueError) as ctx:
            validate_atlas_hit_flags()
        self.assertIn("AtlasFormat=True requires FreeRunningHits=True", str(ctx.exception))

    def test_freerunning_atlas_format_rejects_keep_hits(self):
        """AtlasFormat combined with KeepHits should raise ValueError."""
        FreeRunningFlags.Enable = True
        FreeRunningFlags.AtlasFormat = True
        FreeRunningFlags.KeepHits = True
        with self.assertRaises(ValueError) as ctx:
            validate_atlas_hit_flags()
        self.assertIn("cannot be combined with FreeRunningFlags.KeepHits=True", str(ctx.exception))

    def test_freerunning_output_helpers(self):
        """Verify writes_standard_hits() and ntuple_name() reflect Enable/KeepHits."""
        self.assertTrue(FreeRunningFlags.writes_standard_hits())
        self.assertEqual(FreeRunningFlags.ntuple_name(), "CollectionTree")

        FreeRunningFlags.Enable = True
        self.assertFalse(FreeRunningFlags.writes_standard_hits())
        self.assertEqual(FreeRunningFlags.ntuple_name(), "CollectionTree")

        FreeRunningFlags.KeepHits = True
        self.assertTrue(FreeRunningFlags.writes_standard_hits())
        self.assertEqual(FreeRunningFlags.ntuple_name(), "FreeRunningTree")

    def test_freerunning_prerequisite_emec_charge_collection(self):
        """DoEmecChargeCollection without FreeRunningHits should raise ValueError."""
        FreeRunningFlags.DoEmecChargeCollection = True
        with self.assertRaises(ValueError) as ctx:
            validate_atlas_hit_flags()
        self.assertIn("DoEmecChargeCollection=True requires FreeRunningHits=True", str(ctx.exception))

    def test_emec_charge_collection_requires_files(self):
        """DoEmecChargeCollection with empty file paths should raise ValueError."""
        FreeRunningFlags.Enable = True
        FreeRunningFlags.DoEmecChargeCollection = True
        FreeRunningFlags.EmecTables = ""
        with self.assertRaises(ValueError) as ctx:
            validate_atlas_hit_flags()
        self.assertIn("EmecChargeTables path is empty", str(ctx.exception))

    def test_tile_dual_readout_invalid_split(self):
        """DoTileDualReadout with invalid TilePmtSplit should raise ValueError."""
        CaloHitFlags.DoTileDualReadout = True
        CaloHitFlags.TilePmtSplit = "cubic"
        with self.assertRaises(ValueError) as ctx:
            validate_atlas_hit_flags()
        self.assertIn("Invalid CaloHitFlags.TilePmtSplit", str(ctx.exception))

    def test_tool_defaults_from_flags(self):
        """Verify that Tool Cfg functions automatically pick up flag defaults."""
        CaloHitFlags.ActiveEnergyOnly = True
        CaloHitFlags.DoTileDualReadout = True
        CaloHitFlags.TilePmtSplit = "ushape"

        tile_cfg = TileBoxCellToolCfg("TileDefaultTest")
        self.assertTrue(tile_cfg.ActiveEnergyOnly)
        self.assertEqual(tile_cfg.TileDualReadout, 1)

        # Switch to linear split
        CaloHitFlags.TilePmtSplit = "linear"
        tile_cfg2 = TileBoxCellToolCfg("TileDefaultTest2")
        self.assertEqual(tile_cfg2.TileDualReadout, 2)

        # Accordion tool defaults ActiveEnergyOnly
        CaloHitFlags.ActiveEnergyOnly = False
        emb_cfg = LArAccordionToolCfg("EmbDefaultTest")
        self.assertFalse(emb_cfg.ActiveEnergyOnly)

    def test_emec_charge_collection_from_flags(self):
        """Verify that LArEmecChargeCollectionToolCfg reads FreeRunningFlags directly."""
        FreeRunningFlags.DoEmecChargeCollection = True
        FreeRunningFlags.EmecTables = "/tmp/emec_tables.csv"
        FreeRunningFlags.EmecFieldMap = "/tmp/ec.fieldzv03"
        FreeRunningFlags.EmecHVMap = "/tmp/hv.dat"

        emec_cfg = LArEmecChargeCollectionToolCfg("EmecChargeTest")
        self.assertTrue(emec_cfg.EmecChargeCollection)
        self.assertEqual(emec_cfg.EmecChargeTables, "/tmp/emec_tables.csv")
        self.assertEqual(emec_cfg.EmecChargeFieldMap, "/tmp/ec.fieldzv03")
        self.assertEqual(emec_cfg.EmecChargeHVMap, "/tmp/hv.dat")


if __name__ == "__main__":
    unittest.main()
