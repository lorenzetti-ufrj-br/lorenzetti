"""Unit tests for the Lorenzetti SLURM production system and BigPanDA-lite monitor."""

import json
from pathlib import Path
import tempfile
import unittest

from production.config import CampaignConfig, render_preset_yaml
from production.slurm import (
    build_manifest,
    compress_job_ids,
    generate_chunk_gatekeeper_script,
    generate_gatekeeper_script,
    generate_sbatch_script,
    group_tasks_by_chunk,
    parse_job_range,
    submit_task_chunks,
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

    def test_chunked_submission_and_gatekeeper(self):
        """E2E test: 20 jobs split into 2 chunks of 10 jobs + 80% gatekeeper + sparse retry."""
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            out_dir = base / "camp_20jobs"
            out_dir.mkdir(parents=True)
            yaml_path = out_dir / "campaign.yaml"
            yaml_path.write_text(
                f"""name: camp_20jobs
output_dir: {out_dir}
sample: Zee
input:
  mode: generate
  nov_total: 20
  events_per_job: 1
slurm:
  partition: cpu
  max_array_size: 10
  chunk_min_pass_rate: 0.8
container:
  image: ""
  build_dir: /tmp/build
stages:
  gen:  {{ enabled: true }}
  simu: {{ enabled: false }}
""",
                encoding="utf-8",
            )
            cfg = CampaignConfig.from_yaml(yaml_path)
            self.assertEqual(cfg.n_jobs, 20)
            self.assertEqual(cfg.slurm.max_array_size, 10)

            # 1. Verify 2 chunks of 10 jobs
            chunks = group_tasks_by_chunk(list(range(20)), chunk_size=10)
            self.assertEqual(len(chunks), 2)
            self.assertEqual(chunks[0]["offset"], 0)
            self.assertEqual(chunks[0]["array_spec"], "0-9")
            self.assertEqual(chunks[1]["offset"], 10)
            self.assertEqual(chunks[1]["array_spec"], "0-9")

            # 2. Verify run_array.sbatch uses LZT_TASK_OFFSET
            sbatch = generate_sbatch_script(cfg)
            self.assertIn("LZT_TASK_OFFSET", sbatch.read_text(encoding="utf-8"))

            # 3. Dry-run submit_task_chunks -> writes chunk_plan.json + chunk_gatekeeper_0.sbatch
            res = submit_task_chunks(cfg, sbatch, list(range(20)), chunk_size=10, min_pass_rate=0.8, dry_run=True)
            self.assertEqual(len(res["chunks"]), 2)
            self.assertIn("LZT_TASK_OFFSET=0", " ".join(res["cmd"]))
            self.assertIn("chunk_gatekeeper_0.sbatch", " ".join(res["gate_cmd"]))
            self.assertTrue((out_dir / "chunk_plan.json").exists())

            # 4. Simulate 7/10 DONE (70% < 80%) -> chunk-gatekeeper must ABORT (rc=1)
            status_dir = out_dir / "status"
            status_dir.mkdir(parents=True)
            for i in range(10):
                st = "DONE" if i < 7 else "FAILED"
                (status_dir / f"task_{i:04d}.json").write_text(json.dumps({"task_id": i, "state": st}), encoding="utf-8")

            prod_mgr = Path("reconstruction/reco/scripts/prod_manager.py").resolve()
            r_fail = subprocess.run(
                [sys.executable, str(prod_mgr), "chunk-gatekeeper", str(out_dir), "--chunk-index", "0", "--min-pass-rate", "0.8", "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(r_fail.returncode, 0)
            self.assertIn("ABORTED", r_fail.stdout)

            # 5. Simulate 8/10 DONE (80% >= 80%) -> chunk-gatekeeper must APPROVE & target offset=10
            (status_dir / "task_0007.json").write_text(json.dumps({"task_id": 7, "state": "DONE"}), encoding="utf-8")
            r_ok = subprocess.run(
                [sys.executable, str(prod_mgr), "chunk-gatekeeper", str(out_dir), "--chunk-index", "0", "--min-pass-rate", "0.8", "--dry-run"],
                capture_output=True, text=True,
            )
            self.assertEqual(r_ok.returncode, 0, msg=r_ok.stdout + r_ok.stderr)
            self.assertIn("APPROVED", r_ok.stdout)
            self.assertIn("LZT_TASK_OFFSET=10", r_ok.stdout)

            # 6. Sparse retry across both chunks ([2, 7, 13, 19])
            sparse = group_tasks_by_chunk([2, 7, 13, 19], chunk_size=10)
            self.assertEqual(len(sparse), 2)
            self.assertEqual((sparse[0]["offset"], sparse[0]["array_spec"]), (0, "2,7"))
            self.assertEqual((sparse[1]["offset"], sparse[1]["array_spec"]), (10, "3,9"))


if __name__ == "__main__":
    unittest.main()
