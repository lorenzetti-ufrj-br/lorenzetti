import os
import tempfile
import unittest
import ROOT

from CaloHitBuilder import CaloHitPileupMergeCfg


_CPP_HELPERS = r"""
#include "CaloHit/CaloHitContainer.h"
#include "CaloHit/CaloHitConverter.h"
#include "EventInfo/EventInfoContainer.h"
#include "GaugiKernel/DataHandle.h"
#include "TFile.h"
#include "TTree.h"
#include <memory>
#include <string>
#include <vector>

namespace test_pileup_helpers {

void write_minbias_file(const std::string &path,
                        const std::string &branch_name,
                        unsigned long int lar_hash,
                        unsigned long int tile_hash) {
  TFile f(path.c_str(), "RECREATE");
  TTree t("CollectionTree", "CollectionTree");
  std::vector<xAOD::CaloHit_t> hits;
  t.Branch(branch_name.c_str(), &hits);

  // Entry 0: LAr BC=0 edep=10.0, Tile BC=0 edep=20.0 (pmt0=12.0, pmt1=8.0)
  {
    hits.clear();
    xAOD::CaloHit lar(0.1f, 0.1f, 0.025f, 0.025f, lar_hash, CaloSampling::EMB1, Detector::TTEM, 25.0f, -21, 3);
    lar.edep(0, 10.0f);
    xAOD::CaloHit_t lar_t;
    xAOD::CaloHitConverter cnv;
    cnv.convert(&lar, lar_t);
    hits.push_back(lar_t);

    xAOD::CaloHit tile(0.2f, 0.2f, 0.1f, 0.1f, tile_hash, CaloSampling::TileCal1, Detector::TILE, 25.0f, -7, 7);
    tile.setDualReadout(true);
    tile.edep(0, 20.0f);
    tile.edepPmt(0, 0, 12.0f);
    tile.edepPmt(1, 0, 8.0f);
    xAOD::CaloHit_t tile_t;
    cnv.convert(&tile, tile_t);
    hits.push_back(tile_t);
    t.Fill();
  }

  // Entry 1: LAr BC=0 edep=100.0, Tile BC=0 edep=200.0 (pmt0=120.0, pmt1=80.0)
  {
    hits.clear();
    xAOD::CaloHit lar(0.1f, 0.1f, 0.025f, 0.025f, lar_hash, CaloSampling::EMB1, Detector::TTEM, 25.0f, -21, 3);
    lar.edep(0, 100.0f);
    xAOD::CaloHit_t lar_t;
    xAOD::CaloHitConverter cnv;
    cnv.convert(&lar, lar_t);
    hits.push_back(lar_t);

    xAOD::CaloHit tile(0.2f, 0.2f, 0.1f, 0.1f, tile_hash, CaloSampling::TileCal1, Detector::TILE, 25.0f, -7, 7);
    tile.setDualReadout(true);
    tile.edep(0, 200.0f);
    tile.edepPmt(0, 0, 120.0f);
    tile.edepPmt(1, 0, 80.0f);
    xAOD::CaloHit_t tile_t;
    cnv.convert(&tile, tile_t);
    hits.push_back(tile_t);
    t.Fill();
  }

  t.Write();
  f.Close();
}

void record_signal_event(SG::EventContext &ctx,
                         const std::string &hits_key,
                         const std::string &event_key,
                         unsigned long int lar_hash,
                         unsigned long int tile_hash) {
  auto hits = std::make_unique<xAOD::CaloHitContainer>();

  auto *lar = new xAOD::CaloHit(0.1f, 0.1f, 0.025f, 0.025f, lar_hash, CaloSampling::EMB1, Detector::TTEM, 25.0f, -21, 3);
  lar->edep(0, 5.0f);
  hits->push_back(lar);

  auto *tile = new xAOD::CaloHit(0.2f, 0.2f, 0.1f, 0.1f, tile_hash, CaloSampling::TileCal1, Detector::TILE, 25.0f, -7, 7);
  tile->setDualReadout(true);
  tile->edep(0, 7.0f);
  tile->edepPmt(0, 0, 4.0f);
  tile->edepPmt(1, 0, 3.0f);
  hits->push_back(tile);

  ctx.record(hits_key, hits);

  auto events = std::make_unique<xAOD::EventInfoContainer>();
  auto *evt = new xAOD::EventInfo();
  evt->setRunNumber(42);
  evt->setEventNumber(7);
  evt->setTotalEnergy(12.0f);
  events->push_back(evt);
  ctx.record(event_key, events);
}

const xAOD::CaloHitContainer *get_hits(SG::EventContext &ctx, const std::string &key) {
  return ctx.get<xAOD::CaloHitContainer>(key);
}

const xAOD::EventInfoContainer *get_events(SG::EventContext &ctx, const std::string &key) {
  return ctx.get<xAOD::EventInfoContainer>(key);
}

} // namespace test_pileup_helpers
"""


class TestCaloHitPileupMerge(unittest.TestCase):
    """Unit tests for CaloHitPileupMerge configuration, error handling, and overlay behavior."""

    @classmethod
    def setUpClass(cls):
        ROOT.gROOT.SetBatch(True)
        ROOT.gSystem.Load("liblorenzetti")
        ROOT.gInterpreter.Declare(_CPP_HELPERS)

    def test_cfg_defaults_and_naming(self):
        cfg = CaloHitPileupMergeCfg(
            Name="TestPileupMerge",
            PileupFiles=["dummy.root"],
            PileupAvg=20.0,
            Seed=123,
        )
        self.assertEqual(cfg.name(), "TestPileupMerge")
        self.assertEqual(cfg.BunchIdStart, -21)
        self.assertEqual(cfg.BunchIdEnd, 7)
        self.assertEqual(cfg.Seed, 123)

    def test_empty_pileup_files_fails_explicitly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ROOT.SG.StoreGate(os.path.join(tmpdir, "sg.root"))
            ctx = ROOT.SG.EventContext("EventContext")
            ctx.setStoreGateSvc(store)

            alg = CaloHitPileupMergeCfg(Name="EmptyFilesMerge", PileupFiles=[]).c_ptr()
            self.assertEqual(alg.initialize(), ROOT.StatusCode.SUCCESS)
            with self.assertRaises(Exception):
                alg.bookHistograms(ctx)

    def test_invalid_bcid_window_fails_initialize(self):
        alg = CaloHitPileupMergeCfg(
            Name="BadWindowMerge",
            PileupFiles=["dummy.root"],
            BunchIdStart=5,
            BunchIdEnd=-1,
        ).c_ptr()
        with self.assertRaises(Exception):
            alg.initialize()

    def test_missing_branch_fails_book_histograms(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            mb_path = os.path.join(tmpdir, "minbias.root")
            ROOT.test_pileup_helpers.write_minbias_file(mb_path, "CaloHitContainer_Hits", 1001, 2001)

            store = ROOT.SG.StoreGate(os.path.join(tmpdir, "sg.root"))
            ctx = ROOT.SG.EventContext("EventContext")
            ctx.setStoreGateSvc(store)

            alg = CaloHitPileupMergeCfg(
                Name="WrongBranchMerge",
                PileupFiles=[mb_path],
                PileupHitsKey="DoesNotExist",
            ).c_ptr()
            self.assertEqual(alg.initialize(), ROOT.StatusCode.SUCCESS)
            with self.assertRaises(Exception):
                alg.bookHistograms(ctx)

    def test_overlay_preserves_windows_dual_readout_and_start_entry_zero(self):
        lar_hash = 10000001
        tile_hash = 50000001

        with tempfile.TemporaryDirectory() as tmpdir:
            mb_path = os.path.join(tmpdir, "minbias.root")
            ROOT.test_pileup_helpers.write_minbias_file(mb_path, "CaloHitContainer_Hits", lar_hash, tile_hash)

            store = ROOT.SG.StoreGate(os.path.join(tmpdir, "sg.root"))
            ctx = ROOT.SG.EventContext("EventContext")
            ctx.setStoreGateSvc(store)
            ROOT.test_pileup_helpers.record_signal_event(ctx, "Hits_Sig", "Events_Sig", lar_hash, tile_hash)

            # TruncMu=1 with large PileupAvg forces exactly 1 MinBias interaction per BC.
            # With StartEntry=0 and a 1-BC window [0, 0], it MUST read entry 0 (10 MeV LAr, 20 MeV Tile).
            alg = CaloHitPileupMergeCfg(
                Name="DeterministicMerge",
                PileupFiles=[mb_path],
                PileupAvg=50.0,
                PileupSigma=0.0,
                TruncMu=1.0,
                InputHitsKey="Hits_Sig",
                InputEventKey="Events_Sig",
                OutputHitsKey="Hits_Out",
                OutputEventKey="Events_Out",
                BunchIdStart=0,
                BunchIdEnd=0,
                Seed=42,
                StartEntry=0,
            ).c_ptr()

            self.assertEqual(alg.initialize(), ROOT.StatusCode.SUCCESS)
            self.assertEqual(alg.bookHistograms(ctx), ROOT.StatusCode.SUCCESS)
            self.assertEqual(alg.post_execute(ctx), ROOT.StatusCode.SUCCESS)

            out_hits = ROOT.test_pileup_helpers.get_hits(ctx, "Hits_Out")
            self.assertIsNotNone(out_hits)
            self.assertEqual(out_hits.size(), 2)

            by_hash = {out_hits.at(i).hash(): out_hits.at(i) for i in range(out_hits.size())}
            lar = by_hash[lar_hash]
            tile = by_hash[tile_hash]

            # Detector-specific BC windows preserved (not overwritten)
            self.assertEqual(lar.bcid_start(), -21)
            self.assertEqual(lar.bcid_end(), 3)
            self.assertEqual(tile.bcid_start(), -7)
            self.assertEqual(tile.bcid_end(), 7)

            # Entry 0 (not entry 1!) was overlaid onto BC=0
            self.assertAlmostEqual(lar.edep(0), 5.0 + 10.0, places=3)
            self.assertAlmostEqual(tile.edep(0), 7.0 + 20.0, places=3)

            # Dual readout PMT energies overlaid as well
            self.assertTrue(tile.dualReadout())
            self.assertAlmostEqual(tile.edepPmt(0, 0), 4.0 + 12.0, places=3)
            self.assertAlmostEqual(tile.edepPmt(1, 0), 3.0 + 8.0, places=3)

            out_events = ROOT.test_pileup_helpers.get_events(ctx, "Events_Out")
            self.assertIsNotNone(out_events)
            self.assertEqual(out_events.size(), 1)
            self.assertAlmostEqual(out_events.at(0).avgmu(), 1.0, places=3)

    def test_high_mu_no_poisson_overflow_and_bc_bounds_respected(self):
        lar_hash = 10000002
        tile_hash = 50000002

        with tempfile.TemporaryDirectory() as tmpdir:
            mb_path = os.path.join(tmpdir, "minbias.root")
            ROOT.test_pileup_helpers.write_minbias_file(mb_path, "CaloHitContainer_Hits", lar_hash, tile_hash)

            store = ROOT.SG.StoreGate(os.path.join(tmpdir, "sg.root"))
            ctx = ROOT.SG.EventContext("EventContext")
            ctx.setStoreGateSvc(store)
            ROOT.test_pileup_helpers.record_signal_event(ctx, "Hits_Sig", "Events_Sig", lar_hash, tile_hash)

            # PileupAvg=800 would overflow exp(nAvg) in the old manual poisson();
            # TruncMu=1 keeps runtime instant while exercising TRandom3::Poisson(800).
            # Window [-21, 7] spans both LAr [-21, 3] and Tile [-7, 7].
            alg = CaloHitPileupMergeCfg(
                Name="HighMuWindowMerge",
                PileupFiles=[mb_path],
                PileupAvg=800.0,
                PileupSigma=0.0,
                TruncMu=1.0,
                InputHitsKey="Hits_Sig",
                InputEventKey="Events_Sig",
                OutputHitsKey="Hits_Out",
                OutputEventKey="Events_Out",
                BunchIdStart=-21,
                BunchIdEnd=7,
                Seed=7,
                StartEntry=0,
            ).c_ptr()

            self.assertEqual(alg.initialize(), ROOT.StatusCode.SUCCESS)
            self.assertEqual(alg.bookHistograms(ctx), ROOT.StatusCode.SUCCESS)
            self.assertEqual(alg.post_execute(ctx), ROOT.StatusCode.SUCCESS)

            out_hits = ROOT.test_pileup_helpers.get_hits(ctx, "Hits_Out")
            by_hash = {out_hits.at(i).hash(): out_hits.at(i) for i in range(out_hits.size())}
            lar = by_hash[lar_hash]
            tile = by_hash[tile_hash]

            # LAr receives pileup at BC=-21 and BC=3, NOT at BC=5 (outside [-21, 3])
            self.assertGreater(lar.edep(-21), 0.0)
            self.assertGreater(lar.edep(3), 0.0)
            self.assertEqual(lar.edep(5), 0.0)

            # Tile receives pileup at BC=-7 and BC=7, NOT at BC=-21 (outside [-7, 7])
            self.assertEqual(tile.edep(-21), 0.0)
            self.assertGreater(tile.edep(-7), 0.0)
            self.assertGreater(tile.edep(7), 0.0)
            self.assertGreater(tile.edepPmt(0, 7), 0.0)
            self.assertGreater(tile.edepPmt(1, 7), 0.0)


if __name__ == "__main__":
    unittest.main()
