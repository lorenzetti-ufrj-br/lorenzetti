"""Unified end-to-end reconstruction sequence test parameterized by RecoTestConfig."""

import tempfile
import unittest
from pathlib import Path
from typing import Optional

import ROOT

from test_reco import (
    RecoTestConfig,
    assert_parquet_file,
    assert_root_tree,
    ensure_stage,
    get_reco_config,
    get_session_dir,
    run_cli,
    stage_dir,
)


class TestRecoSequence(unittest.TestCase):
    """Validates EVT -> HIT -> ESD -> AOD -> NTUPLE + Parquet reusing shared session artifacts."""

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

    def test_full_reco_chain(self) -> None:
        """Reuses Zee.EVT.root (if present) and runs HIT -> ESD -> AOD -> NTUPLE + Parquet."""
        nov = self.cfg.nov
        nov_str = str(nov)
        ver_str = str(self.cfg.version)
        det = self.cfg.detector

        evt_file = stage_dir(self.session_dir, "evt") / "Zee.EVT.root"
        hit_file = stage_dir(self.session_dir, "hit") / "Zee.HIT.root"
        esd_file = stage_dir(self.session_dir, "esd") / "Zee.ESD.root"
        aod_file = stage_dir(self.session_dir, "aod") / "Zee.AOD.root"
        aod_2sigma_file = stage_dir(self.session_dir, "aod") / "Zee_2sigma.AOD.root"
        ntuple_file = stage_dir(self.session_dir, "ntuple") / "Zee.NTUPLE.root"
        parquet_file = stage_dir(self.session_dir, "parquet") / "Zee.parquet"

        # 1. Event Generation (reused from test_generators if already created)
        ensure_stage(
            evt_file,
            ["gen_zee.py", "--nov", nov_str, "-o", str(evt_file)],
            tree_name="particles",
            exact_entries=nov,
        )

        # 2. Geant4 Simulation
        res = run_cli(
            [
                "simu_trf.py",
                "-i",
                str(evt_file),
                "-o",
                str(hit_file),
                "--detector",
                det,
                "--version",
                ver_str,
                "-nt",
                "2",
            ]
        )
        self.assertEqual(res.returncode, 0, f"simu_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(hit_file, "CollectionTree", exact_entries=nov)

        # 3. Digitization
        res = run_cli(
            [
                "digit_trf.py",
                "-i",
                str(hit_file),
                "-o",
                str(esd_file),
                "--detector",
                det,
                "--version",
                ver_str,
            ]
        )
        self.assertEqual(res.returncode, 0, f"digit_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(esd_file, "CollectionTree", exact_entries=nov)

        # 4a. Reconstruction (full cells)
        res = run_cli(["reco_trf.py", "-i", str(esd_file), "-o", str(aod_file)])
        self.assertEqual(res.returncode, 0, f"reco_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(aod_file, "CollectionTree", exact_entries=nov)

        # 4b. Reconstruction (Run 4 2-sigma noise suppression)
        res = run_cli(
            [
                "reco_trf.py",
                "-i",
                str(esd_file),
                "-o",
                str(aod_2sigma_file),
                "--filter-by-sigma",
                "--sigma-threshold",
                "2.0",
            ]
        )
        self.assertEqual(res.returncode, 0, f"reco_trf.py (2sigma) failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(aod_2sigma_file, "CollectionTree", exact_entries=nov)

        # 5. Flat Ntuple Export
        res = run_cli(["ntuple_trf.py", "-i", str(aod_file), "-o", str(ntuple_file)])
        self.assertEqual(res.returncode, 0, f"ntuple_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_root_tree(ntuple_file, "physics", min_entries=1)

        # 6. Direct Parquet Export
        res = run_cli(["parquet_trf.py", "-i", str(aod_file), "-o", str(parquet_file)])
        self.assertEqual(res.returncode, 0, f"parquet_trf.py failed:\n{res.stderr}\n{res.stdout}")
        assert_parquet_file(parquet_file, min_rows=1)


if __name__ == "__main__":
    unittest.main()
