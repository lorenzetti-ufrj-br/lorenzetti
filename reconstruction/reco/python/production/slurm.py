"""SLURM sbatch generation, job array helpers, squeue inspection, and job control."""

import json
from pathlib import Path
import subprocess
from typing import Dict, List, Optional, Tuple
from .config import CampaignConfig


def parse_job_range(spec: str, max_jobs: int) -> List[int]:
    """Parse SLURM-style job specs like '0-4', '1,5,10-12' into sorted unique ints."""
    result = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo_s, hi_s = part.split("-", 1)
            lo, hi = int(lo_s), int(hi_s)
            for idx in range(lo, hi + 1):
                if 0 <= idx < max_jobs:
                    result.add(idx)
        else:
            idx = int(part)
            if 0 <= idx < max_jobs:
                result.add(idx)
    return sorted(result)


def compress_job_ids(ids: List[int]) -> str:
    """Compress sorted ints [0,1,2,5,7,8] -> '0-2,5,7-8' for SLURM --array."""
    if not ids:
        return ""
    sorted_ids = sorted(set(ids))
    ranges: List[str] = []
    start = prev = sorted_ids[0]
    for idx in sorted_ids[1:]:
        if idx == prev + 1:
            prev = idx
        else:
            ranges.append(f"{start}-{prev}" if start != prev else str(start))
            start = prev = idx
    ranges.append(f"{start}-{prev}" if start != prev else str(start))
    return ",".join(ranges)


def validate_build_dir(build_dir: str) -> Tuple[bool, List[str]]:
    """Verify that build_dir contains a complete Lorenzetti compilation."""
    if not build_dir:
        return False, ["container.build_dir is empty (source build/lzt_prod_setup.sh or set it in campaign.yaml)"]
    bd = Path(build_dir)
    if not bd.is_dir():
        return False, [f"build_dir does not exist: {bd}"]

    missing: List[str] = []
    lib_so = bd / "liblorenzetti.so"
    if not lib_so.is_file() or lib_so.stat().st_size == 0:
        missing.append("liblorenzetti.so (missing or empty)")

    required = [
        "lzt_setup.sh",
        "python/GaugiKernel",
        "python/production",
        "scripts/reco/prod_worker.py",
        "scripts/reco/simu_trf.py",
    ]
    for rel in required:
        if not (bd / rel).exists():
            missing.append(rel)

    return len(missing) == 0, missing


def build_manifest(cfg: CampaignConfig) -> List[str]:
    """Discover and freeze input files into manifest.json when input.mode == 'directory'."""
    if cfg.input.mode != "directory":
        return []
    files = cfg.discover_input_files()
    if not files:
        raise FileNotFoundError(
            f"No input files matching '{cfg.input.pattern}' in '{cfg.input.dir}'"
        )
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    cfg.manifest_path.write_text(
        json.dumps({"tier": cfg.input.tier, "dir": cfg.input.dir, "files": files}, indent=2),
        encoding="utf-8",
    )
    return files


def generate_sbatch_script(cfg: CampaignConfig) -> Path:
    """Generate <output_dir>/run_array.sbatch for the campaign."""
    slurm_logs = cfg.output_dir / "logs" / "slurm"
    slurm_logs.mkdir(parents=True, exist_ok=True)
    cfg_copy = cfg.output_dir / "campaign.yaml"

    bind_flags = " ".join(f"--bind {b}" for b in cfg.container.binds)
    extra_lines = "\n".join(f"#SBATCH {arg}" for arg in cfg.slurm.extra_sbatch)
    if extra_lines:
        extra_lines += "\n"

    if cfg.container.image:
        exec_block = (
            f'singularity exec {bind_flags} "{cfg.container.image}" bash -c "\n'
            f'  set -euo pipefail\n'
            f'  source {cfg.container.build_dir}/lzt_setup.sh\n'
            f'  prod_worker.py --config {cfg_copy} --task-id ${{SLURM_ARRAY_TASK_ID}}\n'
            f'"\n'
        )
    else:
        exec_block = (
            f'source {cfg.container.build_dir}/lzt_setup.sh\n'
            f'prod_worker.py --config {cfg_copy} --task-id ${{SLURM_ARRAY_TASK_ID}}\n'
        )

    script = (
        f"#!/bin/bash\n"
        f"#SBATCH --job-name={cfg.name}\n"
        f"#SBATCH --partition={cfg.slurm.partition}\n"
        f"#SBATCH --cpus-per-task={cfg.slurm.cpus_per_task}\n"
        f"#SBATCH --mem={cfg.slurm.mem}\n"
        f"#SBATCH --time={cfg.slurm.time}\n"
        f"#SBATCH --output={slurm_logs}/slurm_%A_%a.out\n"
        f"#SBATCH --error={slurm_logs}/slurm_%A_%a.err\n"
        f"{extra_lines}"
        f"\nset -euo pipefail\n"
        f"{exec_block}"
    )

    sbatch_path = cfg.output_dir / "run_array.sbatch"
    sbatch_path.write_text(script, encoding="utf-8")
    sbatch_path.chmod(0o755)
    return sbatch_path


def generate_gatekeeper_script(
    cfg: CampaignConfig,
    scout_jobs: int,
    min_pass_rate: float,
    max_concurrent: Optional[int] = None,
    host_python: Optional[str] = None,
) -> Path:
    """Generate <output_dir>/scout_gatekeeper.sbatch for Auto-Scout promotion (runs on host)."""
    import sys
    slurm_logs = cfg.output_dir / "logs" / "slurm"
    slurm_logs.mkdir(parents=True, exist_ok=True)
    mc_flag = f"--max-concurrent {max_concurrent}" if max_concurrent else ""
    py_exe = host_python or sys.executable
    prod_mgr = f"{cfg.container.build_dir}/scripts/reco/prod_manager.py"

    script = (
        f"#!/bin/bash\n"
        f"#SBATCH --job-name={cfg.name}_gate\n"
        f"#SBATCH --partition={cfg.slurm.partition}\n"
        f"#SBATCH --cpus-per-task=1\n"
        f"#SBATCH --mem=512M\n"
        f"#SBATCH --time=00:05:00\n"
        f"#SBATCH --output={slurm_logs}/gatekeeper_%j.out\n"
        f"#SBATCH --error={slurm_logs}/gatekeeper_%j.err\n"
        f"\nset -euo pipefail\n"
        f"export PYTHONPATH={cfg.container.build_dir}/python:${{PYTHONPATH:-}}\n"
        f"{py_exe} {prod_mgr} gatekeeper {cfg.output_dir} "
        f"--scout-jobs {scout_jobs} --min-pass-rate {min_pass_rate} {mc_flag}\n"
    )
    gate_path = cfg.output_dir / "scout_gatekeeper.sbatch"
    gate_path.write_text(script, encoding="utf-8")
    gate_path.chmod(0o755)
    return gate_path


def submit_sbatch(
    sbatch_path: Path,
    array_spec: Optional[str] = None,
    max_concurrent: Optional[int] = None,
    dependency: Optional[str] = None,
    partition: Optional[str] = None,
    mem: Optional[str] = None,
    time_limit: Optional[str] = None,
    dry_run: bool = False,
) -> Tuple[Optional[str], List[str]]:
    """Invoke sbatch (or return command in dry_run) and return (job_id, cmd)."""
    cmd = ["sbatch", "--parsable"]
    if array_spec:
        arr = f"{array_spec}%{max_concurrent}" if max_concurrent else array_spec
        cmd += ["--array", arr]
    if dependency:
        cmd += ["--dependency", dependency]
    if partition:
        cmd += ["--partition", partition]
    if mem:
        cmd += ["--mem", mem]
    if time_limit:
        cmd += ["--time", time_limit]
    cmd.append(str(sbatch_path))

    if dry_run:
        return None, cmd

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    job_id = res.stdout.strip().split(";")[0]
    return job_id, cmd


def query_squeue(job_name: str) -> Dict[int, Tuple[str, str]]:
    """Return {task_id: (state, slurm_job_id)} for active SLURM jobs matching job_name."""
    try:
        res = subprocess.run(
            ["squeue", "-r", "--noheader", "--name", job_name, "-o", "%i %K %T"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode != 0:
            return {}
    except Exception:
        return {}

    active: Dict[int, Tuple[str, str]] = {}
    for line in res.stdout.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        job_id, task_str, state = parts[0], parts[1], parts[2]
        if task_str.isdigit():
            active[int(task_str)] = (state, job_id)
    return active


def cancel_jobs(job_name: str, task_ids: Optional[List[int]] = None) -> List[str]:
    """Cancel active SLURM jobs for a campaign (all or selected task_ids)."""
    active = query_squeue(job_name)
    if not active:
        return []
    targets: List[str] = []
    if task_ids is None:
        cmd = ["scancel", "--name", job_name]
        subprocess.run(cmd, check=False)
        return [job_name]
    for tid in task_ids:
        if tid in active:
            jid = active[tid][1]
            subprocess.run(["scancel", jid], check=False)
            targets.append(jid)
    return targets


def hold_or_release_jobs(job_name: str, action: str = "hold") -> List[str]:
    """Run scontrol hold/release on active jobs for job_name."""
    active = query_squeue(job_name)
    jids = sorted({jid for _, jid in active.values()})
    for jid in jids:
        subprocess.run(["scontrol", action, jid], check=False)
    return jids
