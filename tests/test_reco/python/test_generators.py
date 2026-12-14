"""End-to-end tests for all Lorenzetti Pythia8 event generator CLIs."""

import tempfile
import unittest
from pathlib import Path
from typing import Optional

import ROOT

from test_reco import (
    RecoTestConfig,
    assert_root_tree,
    get_reco_config,
    get_session_dir,
    run_cli,
    stage_dir,
)


class TestEventGenerators(unittest.TestCase):
    """Validates all event generation scripts and populates <session>/evt/ for downstream tests."""

    cfg: RecoTestConfig
    session_dir: Path
    evt_dir: Path
    _tmp: Optional[tempfile.TemporaryDirectory]

    def setUp(self) -> None:
        ROOT.gROOT.SetBatch(True)
        self.cfg = get_reco_config()
        self.session_dir, self._tmp = get_session_dir()
        self.evt_dir = stage_dir(self.session_dir, "evt")

    def tearDown(self) -> None:
        if self._tmp is not None:
            self._tmp.cleanup()

    def test_gen_zee(self) -> None:
        """Generates Zee.EVT.root (reused by downstream reco, pileup, and monitoring tests)."""
        out_file = self.evt_dir / "Zee.EVT.root"
        res = run_cli(["gen_zee.py", "--nov", str(self.cfg.nov), "-o", str(out_file)])
        self.assertEqual(res.returncode, 0, f"gen_zee.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(out_file, "particles", exact_entries=self.cfg.nov)

    def test_gen_minbias(self) -> None:
        """Generates unified single-BC mb.EVT.root (reused by pileup merge test)."""
        mb_nov = max(4, self.cfg.nov)
        out_file = self.evt_dir / "mb.EVT.root"
        res = run_cli(
            [
                "gen_minbias.py",
                "--nov",
                str(mb_nov),
                "--pileup-per-bunch-crossing",
                "1.0",
                "--bc-id-start",
                "0",
                "--bc-id-end",
                "0",
                "--eta-max",
                "2.5",
                "-o",
                str(out_file),
            ]
        )
        self.assertEqual(res.returncode, 0, f"gen_minbias.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(out_file, "particles", exact_entries=mb_nov)

    def test_gen_jets(self) -> None:
        """Generates 2 JF17 QCD dijet events and validates the particles TTree."""
        out_file = self.evt_dir / "JF17.EVT.root"
        res = run_cli(["gen_jets.py", "--nov", "2", "-o", str(out_file)])
        self.assertEqual(res.returncode, 0, f"gen_jets.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(out_file, "particles", exact_entries=2)

    def test_gen_single_particle(self) -> None:
        """Generates 5 single-electron events and validates the particles TTree."""
        out_file = self.evt_dir / "Electron.EVT.root"
        res = run_cli(
            [
                "gen_single.py",
                "-p",
                "Electron",
                "--eta-min",
                "0",
                "--eta-max",
                "1.8",
                "--nov",
                "5",
                "-o",
                str(out_file),
            ]
        )
        self.assertEqual(res.returncode, 0, f"gen_single.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(out_file, "particles", exact_entries=5)

    def test_gen_overlapped_zee(self) -> None:
        """Generates 2 overlapped Z -> ee events and validates the particles TTree."""
        out_file = self.evt_dir / "OverlappedZee.EVT.root"
        res = run_cli(["gen_overlapped_zee.py", "--nov", "2", "-o", str(out_file)])
        self.assertEqual(res.returncode, 0, f"gen_overlapped_zee.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(out_file, "particles", exact_entries=2)


if __name__ == "__main__":
    unittest.main()
