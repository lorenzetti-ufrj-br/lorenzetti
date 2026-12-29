import unittest
import ROOT
from GeoKernel.DetectorFlags import DetectorType
from GeoKernel.Readout import (
    AtlasReadoutId,
    BoxRZReadout,
    GridReadout,
    TubeElectrodeReadout,
)
from CaloHitBuilder.CaloHitBuilder import CaloHitBuilder
from CaloHitBuilder.CaloHitMaker import CaloHitMakerCfg, AtlasCaloHitMakerCfg
from CaloHitBuilder.CaloHitFlags import CaloHitFlags, FreeRunningFlags
from CaloCellBuilder.CaloCellMaker import CaloCellMakerCfg


class MockVolume:
    def __init__(self):
        self.RMin = 100.0
        self.RMax = 200.0
        self.ZMin = -500.0
        self.ZMax = 500.0
        self.Z = 0.0


class MockGenericSensitive:
    def __init__(self):
        self.EtaBins = [-2.5, 0.0, 2.5]
        self.PhiBins = [-3.14, 0.0, 3.14]
        self.PhiShift = 0.0
        self.Segment = 0
        self.BirksLArK = 0.05832
        self.Readout = GridReadout(
            EtaBins=self.EtaBins,
            PhiBins=self.PhiBins,
            PhiShift=self.PhiShift,
            Segment=self.Segment,
        )


class MockGenericSampling:
    def __init__(self):
        self.Sampling = 1
        self.Detector = 1
        self.CollectionKey = "GenericHits"
        self.Noise = 0.0
        self.BunchIdStart = -7
        self.BunchIdEnd = 7
        self._vol = MockVolume()
        self._sens = MockGenericSensitive()

    def name(self):
        return "GenericSamp"

    def volume(self):
        return self._vol

    def sensitive(self):
        return self._sens


class MockAtlasTileSensitive:
    def __init__(self):
        self.EtaBins = [-0.05, 0.05]
        self.PhiBins = [-3.14, 0.0, 3.14]
        self.PhiShift = 0.0
        self.Segment = 0
        self.BirksLArK = 0.05832
        self.Readout = BoxRZReadout(
            EtaBins=self.EtaBins,
            PhiBins=self.PhiBins,
            PhiShift=self.PhiShift,
            Segment=self.Segment,
            AtlasId=AtlasReadoutId(
                Section=[1],
                Tower=[0],
                TileSampling=[0],
            ),
            CellEta=[0.0],
            CellDeltaEta=[0.1],
            BoxRMin=[100.0],
            BoxRMax=[200.0],
            BoxZMin=[-500.0],
            BoxZMax=[500.0],
            BoxCell=[0],
            RCentre=[150.0],
            ZCentre=[0.0],
            NPmt=[2],
        )


class MockAtlasTileSampling:
    def __init__(self):
        self.Sampling = 5
        self.Detector = 2
        self.CollectionKey = "TileHits"
        self.AbsorberMaterial = "Iron"
        self.Noise = 0.0
        self.BunchIdStart = -6
        self.BunchIdEnd = 4
        self._vol = MockVolume()
        self._sens = MockAtlasTileSensitive()

    def name(self):
        return "TileSamp"

    def volume(self):
        return self._vol

    def sensitive(self):
        return self._sens


class TestCaloHitMakerConfiguration(unittest.TestCase):

    def setUp(self):
        CaloHitFlags.reset()
        FreeRunningFlags.reset()

    def tearDown(self):
        CaloHitFlags.reset()
        FreeRunningFlags.reset()

    def test_generic_sampling_configuration(self):
        samp = MockGenericSampling()
        CaloHitFlags.DoBirksLaw = True
        CaloHitFlags.DoTofCorrection = True
        maker = CaloHitMakerCfg(
            "GenericMaker",
            samp,
            OutputCollectionKey="GenericHits",
        )
        self.assertIsNotNone(maker)
        self.assertEqual(maker.CellIdentifier.name(), "GenericMaker_GridCellTool")
        self.assertEqual(len(maker.EnergyModifiers), 1)
        self.assertEqual(maker.EnergyModifiers[0].name(), "GenericMaker_BirksLawTool")
        self.assertEqual(maker.TimeCorrection.name(), "GenericMaker_TofCorrectionTool")
        self.assertEqual(len(maker.HitRecorders), 1)
        self.assertEqual(maker.HitRecorders[0].name(), "GenericMaker_StandardHitRecorderTool")

    def test_atlas_tile_sampling_configuration(self):
        samp = MockAtlasTileSampling()
        CaloHitFlags.DoBirksLaw = True
        CaloHitFlags.DoTileDualReadout = True
        CaloHitFlags.TilePmtSplit = "ushape"
        CaloHitFlags.DoTofCorrection = True
        FreeRunningFlags.Enable = True
        maker = AtlasCaloHitMakerCfg(
            "TileMaker",
            samp,
            OutputCollectionKey="TileHits",
        )
        self.assertIsNotNone(maker)
        self.assertEqual(maker.CellIdentifier.name(), "TileMaker_TileBoxCellTool")
        self.assertEqual(len(maker.EnergyModifiers), 2)
        self.assertEqual(maker.EnergyModifiers[0].name(), "TileMaker_BirksLawTool")
        self.assertEqual(maker.EnergyModifiers[1].name(), "TileMaker_TileDualReadoutSplitTool")
        self.assertEqual(maker.TimeCorrection.name(), "TileMaker_TilePmtPropagationTimeTool")
        self.assertEqual(len(maker.HitRecorders), 2)
        self.assertEqual(maker.HitRecorders[0].name(), "TileMaker_StandardHitRecorderTool")
        self.assertEqual(maker.HitRecorders[1].name(), "TileMaker_FreeRunningHitRecorderTool")

    def test_hit_maker_and_cell_maker_allocate_identical_hashes(self):
        for samp, maker_cfg in (
            (MockGenericSampling(), CaloHitMakerCfg),
            (MockAtlasTileSampling(), AtlasCaloHitMakerCfg),
        ):
            hit_maker = maker_cfg(f"HitMaker_{samp.name()}", samp)
            cell_maker = CaloCellMakerCfg(f"CellMaker_{samp.name()}", samp)

            hit_tool = hit_maker.CellIdentifier.c_ptr()
            cell_tool = cell_maker.CellIdentifier.c_ptr()
            self.assertEqual(hit_tool.initialize(), ROOT.StatusCode.SUCCESS)
            self.assertEqual(cell_tool.initialize(), ROOT.StatusCode.SUCCESS)

            ctx = ROOT.SG.EventContext("StoreGate")
            hit_col = ROOT.xAOD.CaloHitCollection()
            desc_col = ROOT.xAOD.CaloDetDescriptorCollection()
            self.assertEqual(hit_tool.allocate(ctx, hit_col), ROOT.StatusCode.SUCCESS)
            self.assertEqual(cell_tool.allocate(ctx, desc_col), ROOT.StatusCode.SUCCESS)

            self.assertGreater(hit_col.size(), 0)
            self.assertEqual(hit_col.size(), desc_col.size())
            for k in range(hit_col.size()):
                h = hit_tool.hash(k)
                self.assertTrue(hit_col.count(h))
                self.assertTrue(desc_col.count(h))

    def test_builder_dispatches_by_detector_type(self):
        class MockFcalModule:
            Name = "LAr::FCAL::Module1::A"
            CollectionKey = "Collection_LAr_FCAL_Module1_A"
            AbsorberMaterial = "Copper"
            Sampling = 21
            Detector = 1
            Segment = 0
            Noise = 0.0
            BirksLArK = 0.0486
            BunchIdStart = -21
            BunchIdEnd = 3
            RMin = 70.0
            RMax = 450.0
            ZMin = 4668.5
            ZMax = 5128.3
            Z = 4898.4
            Readout = TubeElectrodeReadout(
                EtaBins=[3.49, 3.51],
                PhiBins=[-3.14159, 3.14159],
                Segment=0,
                Module=1,
                Side=1,
                GapVolume="LAr::FCAL::Module1::A::Gap",
                CopyEtaIndex=[0],
                CopyPhiIndex=[0],
                CopyEta=[3.5],
                CopyPhi=[0.1],
                CopyDeltaEta=[0.2],
                CopyDeltaPhi=[0.2],
                CopyI=[0],
                CopyJ=[0],
                X=[100.0],
                Y=[10.0],
            )

            def name(self):
                return "LAr_FCAL_Module1_A"

            def volume(self):
                return self

            def sensitive(self):
                return self

        class MockGalticDet:
            DetectorType = DetectorType.GALTIC

            def get_samplings(self):
                return [MockGenericSampling()]

        class MockAtlasDet:
            DetectorType = DetectorType.ATLAS

            def get_samplings(self):
                return [MockAtlasTileSampling(), MockFcalModule()]

        CaloHitFlags.reset()
        FreeRunningFlags.reset()
        CaloHitFlags.apply_defaults(Detector=DetectorType.GALTIC)
        galtic_builder = CaloHitBuilder("GalticBuilder")
        galtic_builder.compile(MockGalticDet())
        self.assertEqual(galtic_builder.RecoAlgs[0].CellIdentifier.name(), "CaloHitMaker_GenericHits_GridCellTool")

        CaloHitFlags.reset()
        FreeRunningFlags.reset()
        CaloHitFlags.apply_defaults(Detector=DetectorType.ATLAS)
        atlas_builder = CaloHitBuilder("AtlasBuilder")
        atlas_builder.compile(MockAtlasDet())
        self.assertEqual(atlas_builder.RecoAlgs[0].CellIdentifier.name(), "CaloHitMaker_TileHits_TileBoxCellTool")
        self.assertEqual(
            atlas_builder.RecoAlgs[1].CellIdentifier.name(),
            "CaloHitMaker_Collection_LAr_FCAL_Module1_A_FCalElectrodeTool",
        )
        self.assertEqual(
            atlas_builder.OutputCollectionKeys,
            ["TileHits", "Collection_LAr_FCAL_Module1_A"],
        )

    def test_builder_rejects_unknown_detector_type(self):
        class MockUnknownDet:
            DetectorType = "UNKNOWN_DET"

            def get_samplings(self):
                return []

        builder = CaloHitBuilder("BadBuilder")
        with self.assertRaises(ValueError):
            builder.compile(MockUnknownDet())


if __name__ == "__main__":
    unittest.main()
