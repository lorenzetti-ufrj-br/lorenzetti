"""Unit tests for the Lorenzetti SLURM production system and BigPanDA-lite monitor."""

import json
from pathlib import Path
import tempfile
import unittest

from production.config import CampaignConfig, render_preset_yaml
from production.slurm import (
    build_manifest,
    compress_job_ids,
    generate_gatekeeper_script,
    generate_sbatch_script,
    parse_job_range,
)
from production.stages import build_stage_command, enabled_stages, stage_output_path
from prodview.application.monitor_service import MonitorService
from prodview.domain.models import JobState


class TestProductionArchitecture(unittest.TestCase):
    def test_presets_parse_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            for preset in ("full", "pileup", "evt2hit", "aod2flat", "minbias"):
                p = Path(tmp) / f"{preset}.yaml"
                p.write_text(render_preset_yaml(preset), encoding="utf-8")
                cfg = CampaignConfig.from_yaml(p)
                self.assertTrue(len(enabled_stages(cfg)) >= 1)

    def test_job_range_helpers(self):
        self.assertEqual(parse_job_range("0-4,10,12-13", 20), [0, 1, 2, 3, 4, 10, 12, 13])
        self.assertEqual(compress_job_ids([0, 1, 2, 5, 7, 8, 9]), "0-2,5,7-9")

    def test_directory_mode_manifest_and_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            hit_dir = base / "zee_hits"
            hit_dir.mkdir()
            for i in range(3):
                (hit_dir / f"Zee.HIT.{i:04d}.root").write_bytes(b"fake")

            out_dir = base / "prod_mu60"
            yaml_path = base / "campaign.yaml"
            yaml_path.write_text(
                f"""name: test_mu60
output_dir: {out_dir}
sample: Zee
input:
  mode: directory
  tier: hit
  dir: {hit_dir}
  pattern: "*.HIT.*.root"
slurm:
  partition: xyz
  cpus_per_task: 2
container:
  image: /tmp/test.sif
  build_dir: /tmp/build
stages:
  gen:    {{ enabled: false }}
  simu:   {{ enabled: false }}
  merge:  {{ enabled: true, pileup_dir: /tmp/mb, pileup_avg: 60.0 }}
  digit:  {{ enabled: true, pre_init: "x=1" }}
  reco:   {{ enabled: true, extra_args: "--filter-by-sigma" }}
  ntuple: {{ enabled: true }}
""",
                encoding="utf-8",
            )
            cfg = CampaignConfig.from_yaml(yaml_path)
            files = build_manifest(cfg)
            self.assertEqual(len(files), 3)
            self.assertEqual(cfg.n_jobs, 3)

            cmd_merge = build_stage_command(cfg, "merge", 1)
            self.assertIn("merge_trf.py", cmd_merge)
            self.assertIn("Zee.HIT.0001.root", " ".join(cmd_merge))
            self.assertIn("--pileup-avg", cmd_merge)
            self.assertIn("-v", cmd_merge)

            cmd_digit = build_stage_command(cfg, "digit", 1)
            self.assertIn("--pre-init", cmd_digit)
            self.assertIn("Zee.HIT_Merged.0001.root", " ".join(cmd_digit))
            self.assertIn("-v", cmd_digit)

            sbatch = generate_sbatch_script(cfg)
            self.assertTrue(sbatch.exists())
            self.assertIn("prod_worker.py", sbatch.read_text(encoding="utf-8"))

            gate = generate_gatekeeper_script(cfg, scout_jobs=2, min_pass_rate=0.8)
            self.assertTrue(gate.exists())
            self.assertIn("prod_manager.py gatekeeper", gate.read_text(encoding="utf-8"))

    def test_multi_campaign_monitor_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for cname in ("camp_a", "camp_b"):
                cdir = root / cname
                (cdir / "status").mkdir(parents=True)
                (cdir / "logs" / "tasks" / "task_0001").mkdir(parents=True)
                (cdir / "logs" / "tasks" / "task_0001" / "simu.log").write_text("OOM error\n", encoding="utf-8")
                (cdir / "campaign.yaml").write_text(
                    f"""name: {cname}
output_dir: {cdir}
sample: Zee
input:
  mode: generate
  nov_total: 200
  events_per_job: 100
slurm:
  partition: xyz
stages:
  gen:  {{ enabled: true }}
  simu: {{ enabled: true }}
""",
                    encoding="utf-8",
                )
                (cdir / "status" / "task_0000.json").write_text(
                    json.dumps({
                        "task_id": 0,
                        "state": "DONE",
                        "hostname": "node-01",
                        "stages": {
                            "gen": {"status": "DONE", "duration_s": 2.0},
                            "simu": {"status": "DONE", "duration_s": 10.0},
                        },
                    }),
                    encoding="utf-8",
                )
                (cdir / "status" / "task_0001.json").write_text(
                    json.dumps({
                        "task_id": 1,
                        "state": "FAILED",
                        "hostname": "node-02",
                        "stages": {
                            "gen": {"status": "DONE", "duration_s": 2.1},
                            "simu": {"status": "FAILED", "duration_s": 5.0, "exit_code": 137, "reason": "exit_code=137", "error_tail": "OOM error"},
                        },
                    }),
                    encoding="utf-8",
                )

            svc = MonitorService(root_dir=root, read_only=True)
            ov = svc.get_global_overview()
            self.assertEqual(ov.mode, "multi")
            self.assertEqual(ov.total_campaigns, 2)
            self.assertEqual(ov.total_jobs, 4)
            self.assertEqual(ov.done, 2)
            self.assertEqual(ov.failed, 2)
            self.assertEqual(ov.remaining, 2)

            errs = svc.get_errors("camp_a")
            self.assertEqual(len(errs), 1)
            self.assertEqual(errs[0].stage, "simu")
            self.assertEqual(errs[0].compressed_ids, "1")

            log_txt = svc.get_job_log("camp_a", 1, "simu")
            self.assertIn("OOM error", log_txt)

            cfg_data = svc.get_config("camp_a")
            self.assertEqual(cfg_data["parsed"]["name"], "camp_a")

            with self.assertRaises(PermissionError):
                svc.cancel_campaign("camp_a")


if __name__ == "__main__":
    unittest.main()
