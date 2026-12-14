"""End-to-end monitoring test reusing Zee.AOD.root and generating PDF figures + 16:9 deck."""

import tempfile
import unittest
from pathlib import Path
from typing import Optional

import ROOT

from test_reco import (
    RecoTestConfig,
    ensure_stage,
    get_reco_config,
    get_session_dir,
    run_cli,
    stage_dir,
)
from test_reco.report import generate_monitoring_report


class TestMonitoringSequence(unittest.TestCase):
    """Validates monitoring_trf.py and PDF figure + 16:9 slide deck generation."""

    cfg: RecoTestConfig
    session_dir: Path
    _tmp: Optional[tempfile.TemporaryDirectory]

    def setUp(self) -> None:
        ROOT.gROOT.SetBatch(True)
        self.cfg = get_reco_config()
        self.session_dir, self._tmp = get_session_dir()

    def tearDown(self) -> None:
        if self._tmp is not None:
            self._tmp.cleanup()

    def test_monitoring_and_pdf_deck(self) -> None:
        """Reuses Zee.AOD.root -> runs monitoring_trf.py -> generates PDFs + monitoring_deck.pdf."""
        det = self.cfg.detector
        ver_str = str(self.cfg.version)
        nov = self.cfg.nov
        nov_str = str(nov)

        evt_file = stage_dir(self.session_dir, "evt") / "Zee.EVT.root"
        hit_file = stage_dir(self.session_dir, "hit") / "Zee.HIT.root"
        esd_file = stage_dir(self.session_dir, "esd") / "Zee.ESD.root"
        aod_file = stage_dir(self.session_dir, "aod") / "Zee.AOD.root"
        mon_dir = stage_dir(self.session_dir, "monitoring")
        mon_file = mon_dir / "expert_monitoring.root"
        deck_pdf = mon_dir / "monitoring_deck.pdf"
        figures_dir = mon_dir / "monitoring_pdfs"

        # 1. Reuse Zee.AOD.root if already produced by test_reco_sequence (or build if standalone)
        if not aod_file.is_file():
            ensure_stage(
                evt_file,
                ["gen_zee.py", "--nov", nov_str, "-o", str(evt_file)],
                tree_name="particles",
                exact_entries=nov,
            )
            ensure_stage(
                hit_file,
                ["simu_trf.py", "-i", str(evt_file), "-o", str(hit_file), "--detector", det, "--version", ver_str, "-nt", "2"],
                tree_name="CollectionTree",
                exact_entries=nov,
            )
            ensure_stage(
                esd_file,
                ["digit_trf.py", "-i", str(hit_file), "-o", str(esd_file), "--detector", det, "--version", ver_str],
                tree_name="CollectionTree",
                exact_entries=nov,
            )
            ensure_stage(
                aod_file,
                ["reco_trf.py", "-i", str(esd_file), "-o", str(aod_file)],
                tree_name="CollectionTree",
                exact_entries=nov,
            )

        # 2. Extract Monitoring Histograms
        res = run_cli(["monitoring_trf.py", "-i", str(aod_file), "-o", str(mon_file)])
        self.assertEqual(res.returncode, 0, f"monitoring_trf.py failed:\n{res.stderr}\n{res.stdout}")
        self.assertTrue(mon_file.is_file(), "expert_monitoring.root was not generated.")

        # 3. Generate Individual PDFs + 16:9 Slide Deck
        count, out_deck = generate_monitoring_report(
            input_file=mon_file,
            deck_pdf=deck_pdf,
            figures_dir=figures_dir,
            detector=self.cfg.label,
        )
        self.assertGreater(count, 0, "Expected at least one monitoring histogram.")
        self.assertIsNotNone(out_deck)
        self.assertTrue(deck_pdf.is_file() and deck_pdf.stat().st_size > 0, "monitoring_deck.pdf is missing or empty.")

        pdfs = list(figures_dir.glob("*.pdf"))
        self.assertEqual(len(pdfs), count, f"Expected {count} individual PDFs, found {len(pdfs)}.")


if __name__ == "__main__":
    unittest.main()
