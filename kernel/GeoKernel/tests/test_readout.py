"""
test_readout.py - Unit test suite for GeoKernel.Readout dataclasses and layer/detector contracts.
"""

import math
import unittest

from CaloCell.CaloDefs import CaloSampling, Detector
from GeoKernel import (
    AccordionReadout,
    AtlasReadoutId,
    BoxRZReadout,
    CaloSamplingLayer,
    GridReadout,
    Plates,
    ReadoutSegment,
    ReadoutType,
    TubeElectrodeReadout,
    WedgeModuleReadout,
    WheelCompartmentReadout,
)


class TestGeoKernelReadout(unittest.TestCase):
    """Tests typed Readout dataclasses and their integration with sampling layers."""

    def test_readout_types_and_defaults(self) -> None:
        grid = GridReadout(EtaBins=[-1.0, 0.0, 1.0], PhiBins=[-math.pi, 0.0, math.pi])
        self.assertEqual(grid.Type, ReadoutType.GRID)
        self.assertEqual(grid.PhiShift, 0.0)
        self.assertEqual(grid.Segment, 0)
        self.assertIsNone(grid.AtlasId)

        box = BoxRZReadout(CellEta=[0.05], CellDeltaEta=[0.1], BoxRMin=[2300.0], BoxRMax=[2600.0])
        self.assertEqual(box.Type, ReadoutType.BOX_RZ)
        self.assertEqual(box.UShapePart, -1)
        self.assertEqual(box.UShapeLayer, -1)

        acc = AccordionReadout(EmbMode=1, EmbSampling=2, EmbRegion=0, EmbSampSeg=True)
        self.assertEqual(acc.Type, ReadoutType.ACCORDION)
        self.assertTrue(acc.EmbSampSeg)

        wheel = WheelCompartmentReadout(EmecCompartment=6, EmecEtaScale=40.0, EmecMaxEta=11)
        self.assertEqual(wheel.Type, ReadoutType.WHEEL_COMPARTMENT)

        wedge = WedgeModuleReadout(RadiusModules=32)
        self.assertEqual(wedge.Type, ReadoutType.WEDGE_MODULE)
        self.assertEqual(wedge.RadiusModules, 32)

        tube = TubeElectrodeReadout(Module=1, Side=1, GapVolume="LAr::FCAL::Module1::A::Gap")
        self.assertEqual(tube.Type, ReadoutType.TUBE_ELECTRODE)

        atlas_id = AtlasReadoutId(BarrelEc=1, LArSampling=2, LArRegion=0, EtaIndex=[0, 1, 2])
        self.assertEqual(atlas_id.LArPart, 1)
        self.assertEqual(atlas_id.EtaIndex, [0, 1, 2])

    def test_calo_sampling_layer_default_and_custom_readout(self) -> None:
        layer = CaloSamplingLayer(
            Name="EMB1",
            CollectionKey="Collection_EMB1",
            Sampling=CaloSampling.EMB1,
            Detector=Detector.TTEM,
            RMin=1500.0,
            RMax=1596.0,
            ZSize=6000.0,
            NofLayers=16,
            AbsorberThickness=1.5,
            GapThickness=4.5,
            Plates=Plates.Horizontal,
            DeltaEta=0.1,
            DeltaPhi=math.pi / 16.0,
        )
        readout = layer.Readout
        self.assertIsInstance(readout, GridReadout)
        self.assertEqual(readout.Type, ReadoutType.GRID)
        self.assertEqual(readout.EtaBins, layer.EtaBins)
        self.assertEqual(readout.PhiBins, layer.PhiBins)
        self.assertEqual(readout.Segment, layer.Segment)

        custom = BoxRZReadout(
            EtaBins=layer.EtaBins,
            PhiBins=layer.PhiBins,
            CellEta=[0.0],
            CellDeltaEta=[0.1],
        )
        layer.Readout = custom
        self.assertIs(layer.Readout, custom)

    def test_expand_segments_preserves_readout_contract(self) -> None:
        segs = [
            ReadoutSegment(Segment=0, CollectionKey="Col_0", DeltaEta=0.05, DeltaPhi=math.pi / 16.0, EtaMin=1.5, EtaMax=2.0),
            ReadoutSegment(Segment=1, CollectionKey="Col_1", DeltaEta=0.10, DeltaPhi=math.pi / 16.0, EtaMin=2.0, EtaMax=2.5),
        ]
        layer = CaloSamplingLayer(
            Name="EMEC1",
            CollectionKey="Col_0",
            Sampling=CaloSampling.EMEC1,
            Detector=Detector.TTEM,
            RMin=400.0,
            RMax=2000.0,
            ZSize=400.0,
            Center=(0.0, 0.0, 3900.0),
            NofLayers=1,
            AbsorberThickness=200.0,
            GapThickness=200.0,
            Plates=Plates.Vertical,
            Segments=segs,
            ValidateThickness=False,
        )
        expanded = layer.expand_segments()
        self.assertEqual(len(expanded), 2)
        self.assertEqual(expanded[0].Readout.Type, ReadoutType.GRID)
        self.assertEqual(expanded[0].Readout.Segment, 0)
        self.assertEqual(expanded[1].Readout.Segment, 1)
        self.assertNotEqual(expanded[0].Readout.EtaBins, expanded[1].Readout.EtaBins)

    def test_atlas_v1_sensitive_detector_readout_and_phishift_sync(self) -> None:
        from ATLAS.v1.legacy import PhysicalVolume, Plates as LegacyPlates, SensitiveDetector, atlasLArPhiShift

        pv = PhysicalVolume(
            Name="LAr::EMB1",
            Plates=LegacyPlates.Horizontal,
            AbsorberMaterial="G4_Pb",
            GapMaterial="liquidArgon",
            NofLayers=1,
            AbsorberThickness=1.0,
            GapThickness=1.0,
            RMin=1500.0,
            RMax=1600.0,
            ZSize=6000.0,
            X=0.0,
            Y=0.0,
            Z=0.0,
            Visualization=False,
            Color="cyan",
        )
        sv = SensitiveDetector(pv, DeltaEta=0.1, DeltaPhi=math.pi / 32.0)
        self.assertIsInstance(sv.Readout, GridReadout)
        self.assertEqual(sv.Readout.PhiShift, 0.0)

        shift = -math.pi / 1024.0
        atlasLArPhiShift(sv, shift)
        self.assertAlmostEqual(sv.PhiShift, shift)
        self.assertAlmostEqual(sv.Readout.PhiShift, shift)
        self.assertEqual(sv.Readout.PhiBins, sv.PhiBins)


if __name__ == "__main__":
    unittest.main()
