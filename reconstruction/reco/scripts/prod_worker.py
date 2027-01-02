#!/usr/bin/env python3
"""
prod_worker.py — Per-task SLURM production worker for Lorenzetti.

Executes all enabled stages for a given task_id, validating and skipping stages
whose outputs already exist and are valid, saving per-stage logs, and writing
atomic JSON telemetry to <output_dir>/status/task_XXXX.json.
"""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from typing import Any, Dict, List
import typer

from production.config import CampaignConfig
from production.stages import STAGE_ORDER, build_stage_command, stage_output_path
from production.validators import validate_stage_output

app = typer.Typer(
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Lorenzetti SLURM per-task production worker.",
)


def _save_status(status_file: Path, payload: Dict[str, Any]) -> None:
    status_file.parent.mkdir(parents=True, exist_ok=True)
    payload["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    tmp = status_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(status_file)


@app.command()
def run(
    config: Path = typer.Option(..., "--config", "-c", help="Path to campaign.yaml"),
    task_id: int = typer.Option(..., "--task-id", "-t", help="SLURM array task index (0-based)"),
) -> None:
    """Execute all enabled stages for a single production task."""
    cfg = CampaignConfig.from_yaml(config)
    tid = f"{task_id:04d}"
    log_dir = cfg.output_dir / "logs" / "tasks" / f"task_{tid}"
    log_dir.mkdir(parents=True, exist_ok=True)
    status_file = cfg.output_dir / "status" / f"task_{tid}.json"

    state: Dict[str, Any] = {
        "task_id": task_id,
        "slurm_job_id": os.environ.get("SLURM_ARRAY_JOB_ID", "local"),
        "hostname": socket.gethostname(),
        "state": "RUNNING",
        "current_stage": None,
        "stages": {},
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    _save_status(status_file, state)

    expected_events = cfg.events_for_task(task_id)

    for stage_name in STAGE_ORDER:
        sc = cfg.stages.get(stage_name)
        if not sc or not sc.enabled:
            continue

        out_path = stage_output_path(cfg, stage_name, task_id)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        min_entries = expected_events if (
            cfg.input.mode == "generate" and stage_name in ("gen", "simu", "merge", "digit")
        ) else 1

        # 1. Pre-check: skip if output already exists and is valid
        valid, reason = validate_stage_output(stage_name, out_path, min_entries=min_entries)
        if valid:
            print(f"[task {tid}] [SKIP] {stage_name}: {out_path.name} ({reason})", flush=True)
            state["stages"][stage_name] = {
                "status": "SKIPPED",
                "reason": reason,
                "duration_s": 0.0,
                "output": str(out_path),
            }
            _save_status(status_file, state)
            continue

        # Remove partial or corrupt file before re-running
        if out_path.exists():
            print(f"[task {tid}] [CLEAN] {stage_name}: invalid ({reason}), removing {out_path}", flush=True)
            out_path.unlink()

        # 2. Execute stage CLI and capture per-stage log
        cmd = build_stage_command(cfg, stage_name, task_id)
        stage_log = log_dir / f"{stage_name}.log"
        print(f"[task {tid}] [RUN]  {stage_name}: {' '.join(cmd)}", flush=True)

        state["current_stage"] = stage_name
        state["stages"][stage_name] = {
            "status": "RUNNING",
            "cmd": " ".join(cmd),
            "log": str(stage_log),
        }
        _save_status(status_file, state)

        t0 = time.time()
        last_flush = t0
        lines: List[str] = []
        with open(stage_log, "w", encoding="utf-8") as lf:
            with subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            ) as proc:
                assert proc.stdout is not None
                for line in proc.stdout:
                    lines.append(line)
                    lf.write(line)
                    sys.stdout.write(line)
                    now = time.time()
                    if now - last_flush >= 5.0:
                        lf.flush()
                        sys.stdout.flush()
                        last_flush = now
                rc = proc.wait()
            lf.flush()
            sys.stdout.flush()

        duration = round(time.time() - t0, 2)

        # 3. Post-execution validation
        if rc != 0:
            valid_after, reason_after = False, f"exit_code={rc}"
        else:
            valid_after, reason_after = validate_stage_output(
                stage_name, out_path, min_entries=min_entries
            )

        if not valid_after:
            print(f"[task {tid}] [FAIL] {stage_name}: {reason_after} (log: {stage_log})", flush=True)
            state["state"] = "FAILED"
            state["stages"][stage_name] = {
                "status": "FAILED",
                "duration_s": duration,
                "exit_code": rc,
                "reason": reason_after,
                "log": str(stage_log),
                "output": str(out_path),
                "error_tail": "".join(lines[-20:]),
            }
            _save_status(status_file, state)
            raise typer.Exit(code=rc if rc != 0 else 1)

        print(f"[task {tid}] [DONE] {stage_name}: {duration}s ({reason_after})", flush=True)
        state["stages"][stage_name] = {
            "status": "DONE",
            "duration_s": duration,
            "reason": reason_after,
            "log": str(stage_log),
            "output": str(out_path),
        }
        _save_status(status_file, state)

    state["state"] = "DONE"
    state["current_stage"] = None
    _save_status(status_file, state)
    print(f"[task {tid}] All enabled stages completed successfully.", flush=True)


if __name__ == "__main__":
    app()
