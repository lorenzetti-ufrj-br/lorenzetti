"""End-to-end pileup overlay sequence test reusing shared Zee.HIT.root and mb.EVT.root."""

import tempfile
import unittest
from pathlib import Path
from typing import Optional

import ROOT

from test_reco import (
    RecoTestConfig,
    assert_root_tree,
    ensure_stage,
    get_reco_config,
    get_session_dir,
    run_cli,
    stage_dir,
)


class TestPileupMergeSequence(unittest.TestCase):
    """Validates hit-level pileup merge and reco reusing prior session artifacts."""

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

    def test_pileup_overlay_chain(self) -> None:
        """Reuses mb.EVT.root and Zee.HIT.root, simulates mb.HIT.root, merges, digitizes, and reconstructs."""
        det = self.cfg.detector
        ver_str = str(self.cfg.version)
        nov = self.cfg.nov
        nov_str = str(nov)
        mb_nov = max(4, nov)
        mb_nov_str = str(mb_nov)

        mb_evt = stage_dir(self.session_dir, "evt") / "mb.EVT.root"
        mb_hit = stage_dir(self.session_dir, "hit") / "mb.HIT.root"
        zee_evt = stage_dir(self.session_dir, "evt") / "Zee.EVT.root"
        zee_hit = stage_dir(self.session_dir, "hit") / "Zee.HIT.root"
        merged_hit = stage_dir(self.session_dir, "hit") / "Zee.merged.HIT.root"
        merged_esd = stage_dir(self.session_dir, "esd") / "Zee.merged.ESD.root"
        merged_aod = stage_dir(self.session_dir, "aod") / "Zee.merged.AOD.root"

        # 1. Reuse or generate mb.EVT.root, then simulate mb.HIT.root
        ensure_stage(
            mb_evt,
            ["gen_minbias.py", "--nov", mb_nov_str, "--eta-max", "2.5", "-o", str(mb_evt)],
            tree_name="particles",
            exact_entries=mb_nov,
        )
        ensure_stage(
            mb_hit,
            ["simu_trf.py", "-i", str(mb_evt), "-o", str(mb_hit), "--detector", det, "--version", ver_str, "-nt", "2"],
            tree_name="CollectionTree",
            exact_entries=mb_nov,
        )

        # 2. Reuse Zee.HIT.root (only generates/simulates if run standalone)
        if not zee_hit.is_file():
            ensure_stage(
                zee_evt,
                ["gen_zee.py", "--nov", nov_str, "-o", str(zee_evt)],
                tree_name="particles",
                exact_entries=nov,
            )
        ensure_stage(
            zee_hit,
            ["simu_trf.py", "-i", str(zee_evt), "-o", str(zee_hit), "--detector", det, "--version", ver_str, "-nt", "2"],
            tree_name="CollectionTree",
            exact_entries=nov,
        )

        # 3. Hit-level Pileup Overlay
        res = run_cli(
            [
                "merge_trf.py",
                "-i",
                str(zee_hit),
                "--pileup-files",
                str(mb_hit),
                "--pileup-avg",
                "2.0",
                "-o",
                str(merged_hit),
            ]
        )
        self.assertEqual(res.returncode, 0, f"merge_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(merged_hit, "CollectionTree", exact_entries=nov)

        # 4. Digitization & Reconstruction on Merged Hits
        res = run_cli(
            ["digit_trf.py", "-i", str(merged_hit), "-o", str(merged_esd), "--detector", det, "--version", ver_str]
        )
        self.assertEqual(res.returncode, 0, f"digit_trf.py (merged) failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(merged_esd, "CollectionTree", exact_entries=nov)

        res = run_cli(["reco_trf.py", "-i", str(merged_esd), "-o", str(merged_aod)])
        self.assertEqual(res.returncode, 0, f"reco_trf.py (merged) failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(merged_aod, "CollectionTree", exact_entries=nov)


if __name__ == "__main__":
    unittest.main()
