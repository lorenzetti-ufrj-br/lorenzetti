#!/usr/bin/env python3
"""
prod_manager.py — SLURM Production Campaign Manager & BigPanDA-lite Monitor CLI.

Subcommands:
  init       Generate a campaign.yaml template from a preset
  submit     Submit a SLURM Job Array (supports --scout, --auto-scout, --jobs, --dry-run)
  gatekeeper Evaluate Scout Jobs and auto-promote remaining jobs (invoked by SLURM)
  status     Show campaign progress, remaining jobs, SLURM queue state, and stage stats
  diagnose   Group failures by (stage, reason) and display error tails & log paths
  retry      Re-submit FAILED or incomplete tasks (alias: resubmit)
  cancel     Cancel active SLURM jobs for a campaign
  hold       Hold pending SLURM jobs
  release    Release held SLURM jobs
  clean      Remove stage outputs (and downstream tiers) to force reprocessing
  monitor    Launch BigPanDA-lite FastAPI Web UI (single campaign or multi-campaign root dir)
"""

from collections import defaultdict
import json
from pathlib import Path
import shutil
import time
from typing import Any, Dict, List, Optional
import typer
from rich.console import Console
from rich.table import Table

from production.config import CampaignConfig, render_preset_yaml
from production.slurm import (
    build_manifest,
    cancel_jobs,
    compress_job_ids,
    generate_chunk_gatekeeper_script,
    generate_gatekeeper_script,
    generate_sbatch_script,
    hold_or_release_jobs,
    parse_job_range,
    query_squeue,
    submit_sbatch,
    submit_task_chunks,
    validate_build_dir,
)
from production.stages import downstream_stages, enabled_stages, stage_output_path
from production.validators import validate_stage_output

app = typer.Typer(
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Lorenzetti SLURM Production Manager.",
)
console = Console()


def _load_campaign(prod_dir: Path) -> CampaignConfig:
    cfg_path = prod_dir / "campaign.yaml"
    if not cfg_path.exists():
        console.print(f"[red]Error:[/red] {cfg_path} not found.")
        raise typer.Exit(code=1)
    return CampaignConfig.from_yaml(cfg_path)


def _read_task_statuses(cfg: CampaignConfig) -> Dict[int, Dict[str, Any]]:
    status_dir = cfg.output_dir / "status"
    result: Dict[int, Dict[str, Any]] = {}
    if not status_dir.exists():
        return result
    for p in status_dir.glob("task_*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            result[int(data["task_id"])] = data
        except Exception:
            continue
    return result


def _save_campaign_state(output_dir: Path, updates: Dict[str, Any]) -> None:
    state_file = output_dir / "campaign_state.json"
    current: Dict[str, Any] = {}
    if state_file.exists():
        try:
            current = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            current = {}
    current.update(updates)
    current["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    state_file.write_text(json.dumps(current, indent=2), encoding="utf-8")


@app.command()
def init(
    output: Path = typer.Argument(Path("campaign.yaml"), help="Destination YAML file"),
    preset: str = typer.Option("full", "--preset", "-p", help="Preset: full|pileup|evt2hit|aod2flat|minbias"),
) -> None:
    """Generate a campaign.yaml template from a preset."""
    content = render_preset_yaml(preset)
    output.write_text(content, encoding="utf-8")
    console.print(f"[green]Created[/green] {output} (preset={preset})")


@app.command()
def submit(
    config: Path = typer.Argument(..., help="Path to campaign.yaml"),
    scout: bool = typer.Option(False, "--scout", help="Submit only scout jobs (manual pilot)"),
    auto_scout: bool = typer.Option(False, "--auto-scout", help="Submit scout jobs + SLURM gatekeeper for auto-promotion"),
    no_scout: bool = typer.Option(False, "--no-scout", help="Disable automatic Auto-Scout for campaigns with >10 jobs"),
    scout_jobs: Optional[int] = typer.Option(None, "--scout-jobs", "--n-scout", help="Number of scout jobs (default: 5)"),
    min_pass_rate: Optional[float] = typer.Option(None, "--min-pass-rate", help="Minimum pass fraction (default: 0.8)"),
    jobs: Optional[str] = typer.Option(None, "--jobs", "--tasks", help="Explicit job range, e.g. '0-4' or '1,5,10'"),
    queue: Optional[str] = typer.Option(None, "--queue", "--partition", help="Override SLURM partition/queue"),
    max_concurrent: Optional[int] = typer.Option(None, "--max-concurrent", help="Override --array %M throttling"),
    max_tasks: Optional[int] = typer.Option(None, "--max-tasks", help="Max tasks per SLURM array chunk (default: slurm.max_array_size=1000)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Generate scripts and print sbatch commands without submitting"),
) -> None:
    """Prepare campaign directory and submit SLURM Job Array."""
    cfg = CampaignConfig.from_yaml(config)
    ok_build, missing_items = validate_build_dir(cfg.container.build_dir)
    if not ok_build:
        console.print(f"[red]Invalid Lorenzetti build_dir:[/red] {cfg.container.build_dir or '<unset>'}")
        for item in missing_items:
            console.print(f"  - missing: {item}")
        console.print("Build Lorenzetti inside Singularity first (`make`) and run `source build/lzt_prod_setup.sh`.")
        raise typer.Exit(code=1)

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    frozen_yaml = cfg.raw_yaml.replace("build_dir: auto", f"build_dir: {cfg.container.build_dir}")
    (cfg.output_dir / "campaign.yaml").write_text(frozen_yaml, encoding="utf-8")

    if cfg.input.mode == "directory":
        files = build_manifest(cfg)
        console.print(f"Discovered [cyan]{len(files)}[/cyan] input files -> frozen in manifest.json")

    total = cfg.n_jobs
    sbatch_path = generate_sbatch_script(cfg)
    mc = max_concurrent if max_concurrent is not None else cfg.slurm.max_concurrent
    part = queue or cfg.slurm.partition

    eff_scout_jobs = scout_jobs if scout_jobs is not None else cfg.scout.n_jobs
    eff_pass_rate = min_pass_rate if min_pass_rate is not None else cfg.scout.min_pass_rate

    # Automatically enable Auto-Scout for campaigns with > 10 jobs unless --no-scout / --jobs / --scout is given
    if not auto_scout and not scout and not no_scout and not jobs and (total > 10 or cfg.scout.enabled):
        auto_scout = True
        console.print(
            f"[cyan]Auto-Scout enabled automatically[/cyan] "
            f"(total={total} > 10, scout_jobs={eff_scout_jobs}, min_pass_rate={eff_pass_rate:.0%}; use --no-scout to bypass)"
        )

    if auto_scout:
        n_sc = min(eff_scout_jobs, total)
        scout_spec = f"0-{n_sc - 1}" if n_sc > 1 else "0"
        scout_jid, scout_cmd = submit_sbatch(
            sbatch_path, array_spec=scout_spec, max_concurrent=mc, partition=part, dry_run=dry_run
        )
        gate_path = generate_gatekeeper_script(cfg, scout_jobs=n_sc, min_pass_rate=eff_pass_rate, max_concurrent=mc)
        dep = f"afterany:{scout_jid or '<SCOUT_JOBID>'}"
        gate_jid, gate_cmd = submit_sbatch(gate_path, dependency=dep, partition=part, dry_run=dry_run)

        if dry_run:
            console.print("[yellow][DRY-RUN Auto-Scout][/yellow]")
            console.print("  1. Scout:     ", " ".join(scout_cmd))
            console.print("  2. Gatekeeper:", " ".join(gate_cmd))
            return

        _save_campaign_state(cfg.output_dir, {
            "scout_status": "SCOUTING",
            "scout_job_id": scout_jid,
            "gatekeeper_job_id": gate_jid,
            "scout_jobs": n_sc,
            "scout_total": n_sc,
            "min_pass_rate": eff_pass_rate,
        })
        console.print(f"[green]Submitted Auto-Scout[/green]: scout={scout_jid} ({scout_spec}), gatekeeper={gate_jid}")
        return

    if scout:
        n_sc = min(eff_scout_jobs, total)
        target_ids = list(range(n_sc))
    elif jobs:
        target_ids = parse_job_range(jobs, total)
    else:
        target_ids = list(range(total))

    eff_max_tasks = max_tasks if max_tasks is not None else cfg.slurm.max_array_size
    res = submit_task_chunks(
        cfg,
        sbatch_path,
        target_ids,
        chunk_size=eff_max_tasks,
        min_pass_rate=eff_pass_rate,
        max_concurrent=mc,
        partition=part,
        dry_run=dry_run,
    )
    chunks = res["chunks"]
    if dry_run:
        console.print(f"[yellow][DRY-RUN ({len(chunks)} chunk(s), max_tasks={eff_max_tasks})][/yellow]")
        console.print("  Chunk 0:   ", " ".join(res["cmd"]))
        if res["gate_cmd"]:
            console.print("  Gatekeeper:", " ".join(res["gate_cmd"]))
        return

    _save_campaign_state(cfg.output_dir, {
        "last_job_id": res["job_id"],
        "last_array": res["array_spec"],
        "total_chunks": len(chunks),
        "chunk_gatekeeper_job_id": res["gatekeeper_job_id"],
    })
    msg = f"[green]Submitted[/green] SLURM Job {res['job_id']} (chunk 1/{len(chunks)}, --array={res['array_spec']}, offset={res['offset']}, total={len(target_ids)})"
    if res["gatekeeper_job_id"]:
        msg += f" + chunk-gatekeeper={res['gatekeeper_job_id']} (>= {eff_pass_rate:.0%} DONE)"
    console.print(msg)


@app.command()
def gatekeeper(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    scout_jobs: int = typer.Option(5, "--scout-jobs"),
    min_pass_rate: float = typer.Option(0.8, "--min-pass-rate"),
    max_concurrent: Optional[int] = typer.Option(None, "--max-concurrent"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Evaluate Scout Jobs and auto-promote remaining jobs if pass_rate >= min_pass_rate."""
    cfg = _load_campaign(prod_dir)
    statuses = _read_task_statuses(cfg)
    n_sc = min(scout_jobs, cfg.n_jobs)
    n_done = sum(1 for i in range(n_sc) if statuses.get(i, {}).get("state") == "DONE")
    pass_rate = n_done / max(1, n_sc)

    console.print(f"[Gatekeeper] Scout result: {n_done}/{n_sc} DONE ({pass_rate:.1%}), threshold={min_pass_rate:.1%}")
    if pass_rate < min_pass_rate:
        _save_campaign_state(cfg.output_dir, {
            "scout_status": "SCOUT ABORTED",
            "scout_passed": n_done,
            "scout_total": n_sc,
            "scout_pass_rate": round(pass_rate, 3),
        })
        console.print("[red][Gatekeeper] ABORTED[/red] — pass rate below threshold. Remaining jobs NOT submitted.")
        raise typer.Exit(code=1)

    remaining = [i for i in range(cfg.n_jobs) if statuses.get(i, {}).get("state") != "DONE"]
    if not remaining:
        _save_campaign_state(cfg.output_dir, {"scout_status": "AUTO-PROMOTED", "scout_passed": n_done, "scout_total": n_sc})
        console.print("[green][Gatekeeper] All jobs already DONE.[/green]")
        return

    sbatch_path = cfg.output_dir / "run_array.sbatch"
    mc = max_concurrent if max_concurrent is not None else cfg.slurm.max_concurrent
    res = submit_task_chunks(
        cfg,
        sbatch_path,
        remaining,
        chunk_size=cfg.slurm.max_array_size,
        min_pass_rate=min_pass_rate,
        max_concurrent=mc,
        dry_run=dry_run,
    )
    _save_campaign_state(cfg.output_dir, {
        "scout_status": "AUTO-PROMOTED",
        "scout_passed": n_done,
        "scout_total": n_sc,
        "promoted_job_id": res["job_id"],
        "total_chunks": len(res["chunks"]),
        "chunk_gatekeeper_job_id": res["gatekeeper_job_id"],
    })
    console.print(
        f"[green][Gatekeeper] APPROVED[/green] — submitted chunk 1/{len(res['chunks'])} "
        f"({len(remaining)} remaining jobs): {' '.join(res['cmd'])}"
    )


@app.command("chunk-gatekeeper")
def chunk_gatekeeper(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    chunk_index: int = typer.Option(0, "--chunk-index", help="Completed chunk index (0-based)"),
    min_pass_rate: float = typer.Option(0.8, "--min-pass-rate", help="Minimum DONE fraction to promote next chunk"),
    max_concurrent: Optional[int] = typer.Option(None, "--max-concurrent"),
    queue: Optional[str] = typer.Option(None, "--queue", "--partition"),
    mem: Optional[str] = typer.Option(None, "--mem"),
    time_limit: Optional[str] = typer.Option(None, "--time"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Evaluate a completed chunk and auto-submit the next chunk if DONE >= min_pass_rate."""
    cfg = _load_campaign(prod_dir)
    plan_path = cfg.output_dir / "chunk_plan.json"
    if not plan_path.exists():
        console.print(f"[red][ChunkGatekeeper] Missing {plan_path}[/red]")
        raise typer.Exit(code=1)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    chunks = plan.get("chunks", [])
    if chunk_index < 0 or chunk_index >= len(chunks):
        console.print(f"[red][ChunkGatekeeper] Invalid chunk_index={chunk_index} (total={len(chunks)})[/red]")
        raise typer.Exit(code=1)

    cur_ids = [int(x) for x in chunks[chunk_index]["real_ids"]]
    statuses = _read_task_statuses(cfg)
    n_done = sum(1 for tid in cur_ids if statuses.get(tid, {}).get("state") == "DONE")
    pass_rate = n_done / max(1, len(cur_ids))
    console.print(
        f"[ChunkGatekeeper] Chunk {chunk_index + 1}/{len(chunks)}: "
        f"{n_done}/{len(cur_ids)} DONE ({pass_rate:.1%}), threshold={min_pass_rate:.1%}"
    )

    if pass_rate < min_pass_rate:
        _save_campaign_state(cfg.output_dir, {
            "chunk_status": f"CHUNK {chunk_index + 1} ABORTED",
            "chunk_passed": n_done,
            "chunk_total": len(cur_ids),
            "chunk_pass_rate": round(pass_rate, 3),
        })
        console.print("[red][ChunkGatekeeper] ABORTED[/red] — pass rate below threshold. Next chunk NOT submitted.")
        raise typer.Exit(code=1)

    next_idx = chunk_index + 1
    if next_idx >= len(chunks):
        _save_campaign_state(cfg.output_dir, {"chunk_status": "ALL CHUNKS SUBMITTED"})
        console.print("[green][ChunkGatekeeper] Final chunk completed.[/green]")
        return

    nxt = chunks[next_idx]
    sbatch_path = cfg.output_dir / "run_array.sbatch"
    if not sbatch_path.exists():
        sbatch_path = generate_sbatch_script(cfg)
    eff_mc = max_concurrent if max_concurrent is not None else cfg.slurm.max_concurrent
    jid, cmd = submit_sbatch(
        sbatch_path,
        array_spec=str(nxt["array_spec"]),
        max_concurrent=eff_mc,
        partition=queue,
        mem=mem,
        time_limit=time_limit,
        export_env={"LZT_TASK_OFFSET": str(nxt["offset"])},
        dry_run=dry_run,
    )

    next_gate_jid: Optional[str] = None
    if next_idx + 1 < len(chunks):
        gate_path = generate_chunk_gatekeeper_script(
            cfg,
            chunk_index=next_idx,
            min_pass_rate=min_pass_rate,
            max_concurrent=eff_mc,
            partition=queue,
            mem=mem,
            time_limit=time_limit,
        )
        dep = f"afterany:{jid or f'<CHUNK{next_idx}_JOBID>'}"
        next_gate_jid, _ = submit_sbatch(gate_path, dependency=dep, partition=queue, dry_run=dry_run)

    _save_campaign_state(cfg.output_dir, {
        "chunk_status": f"CHUNK {next_idx + 1}/{len(chunks)} SUBMITTED",
        "last_job_id": jid,
        "last_array": str(nxt["array_spec"]),
        "chunk_gatekeeper_job_id": next_gate_jid,
    })
    console.print(
        f"[green][ChunkGatekeeper] APPROVED[/green] — submitted chunk {next_idx + 1}/{len(chunks)} "
        f"(offset={nxt['offset']}): {' '.join(cmd)}"
    )


@app.command()
def status(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    deep_validate: bool = typer.Option(False, "--deep-validate", help="Re-validate output files on disk"),
) -> None:
    """Display campaign progress, remaining jobs, SLURM queue state, and per-stage stats."""
    cfg = _load_campaign(prod_dir)
    total = cfg.n_jobs
    statuses = _read_task_statuses(cfg)
    active_slurm = query_squeue(cfg.name)
    stages = enabled_stages(cfg)

    counts = {"DONE": 0, "RUNNING": 0, "PENDING": 0, "FAILED": 0, "NOT_STARTED": 0}
    stage_done = defaultdict(int)
    stage_run = defaultdict(int)
    stage_fail = defaultdict(int)
    stage_times: Dict[str, List[float]] = defaultdict(list)

    for tid in range(total):
        st = statuses.get(tid)
        if deep_validate and stages:
            last_stage = stages[-1]
            ok, _ = validate_stage_output(last_stage, stage_output_path(cfg, last_stage, tid))
            if ok:
                counts["DONE"] += 1
                for s in stages:
                    stage_done[s] += 1
                continue

        if st and st.get("state") == "DONE":
            counts["DONE"] += 1
        elif tid in active_slurm:
            sq_state = active_slurm[tid][0]
            counts["RUNNING" if sq_state == "RUNNING" else "PENDING"] += 1
        elif st and st.get("state") == "FAILED":
            counts["FAILED"] += 1
        elif st and st.get("state") == "RUNNING":
            counts["FAILED"] += 1  # Orphaned (not in squeue)
        else:
            counts["NOT_STARTED"] += 1

        if st:
            for s, info in st.get("stages", {}).items():
                ss = info.get("status")
                if ss in ("DONE", "SKIPPED"):
                    stage_done[s] += 1
                    if info.get("duration_s", 0) > 0:
                        stage_times[s].append(float(info["duration_s"]))
                elif ss == "RUNNING":
                    stage_run[s] += 1
                elif ss == "FAILED":
                    stage_fail[s] += 1

    remaining = total - counts["DONE"]
    pct = 100.0 * counts["DONE"] / max(1, total)
    console.print(f"\n[bold]Campaign:[/bold] {cfg.name} ({total} jobs | Queue: {cfg.slurm.partition})")
    console.print(f"[bold]Progress:[/bold] [green]{counts['DONE']}/{total} DONE ({pct:.1f}%)[/green] | [yellow]{remaining} REMAINING[/yellow]")
    console.print(
        f"  DONE: {counts['DONE']}  |  RUNNING: {counts['RUNNING']}  |  PENDING: {counts['PENDING']}  "
        f"|  FAILED: {counts['FAILED']}  |  NOT_STARTED: {counts['NOT_STARTED']}\n"
    )

    table = Table(title="Stage Completion")
    for col in ("Stage", "Done", "Running", "Failed", "Remaining", "Avg Time"):
        table.add_column(col, justify="right" if col != "Stage" else "left")
    for s in stages:
        avg_t = f"{sum(stage_times[s]) / len(stage_times[s]):.1f} s" if stage_times[s] else "-"
        table.add_row(s, str(stage_done[s]), str(stage_run[s]), str(stage_fail[s]), str(total - stage_done[s]), avg_t)
    console.print(table)


@app.command()
def diagnose(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    stage: Optional[str] = typer.Option(None, "--stage", help="Filter failures by stage"),
    show_logs: int = typer.Option(3, "--show-logs", help="Number of error_tail snippets per error group"),
) -> None:
    """Group failures by (stage, reason) and display diagnostics and log paths."""
    cfg = _load_campaign(prod_dir)
    statuses = _read_task_statuses(cfg)
    groups: Dict[tuple, List[Dict[str, Any]]] = defaultdict(list)

    for tid, st in sorted(statuses.items()):
        if st.get("state") != "FAILED":
            continue
        for s, info in st.get("stages", {}).items():
            if info.get("status") != "FAILED":
                continue
            if stage and s != stage:
                continue
            key = (s, info.get("reason", "unknown"))
            groups[key].append({"task_id": tid, "hostname": st.get("hostname", "?"), **info})

    if not groups:
        console.print("[green]No failed tasks found.[/green]")
        return

    for (s, reason), items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        ids_str = compress_job_ids([x["task_id"] for x in items])
        console.print(f"\n[red][{s}][/red] {reason} — [bold]{len(items)} tasks[/bold] ({ids_str})")
        for item in items[:show_logs]:
            console.print(f"  task_{item['task_id']:04d} @ {item['hostname']} | log: {item.get('log')}")
            if item.get("error_tail"):
                console.print(f"  [dim]{item['error_tail'].strip()}[/dim]")


def _retry_impl(
    prod_dir: Path,
    jobs: Optional[str],
    mem: Optional[str],
    time_limit: Optional[str],
    queue: Optional[str],
    dry_run: bool,
    max_tasks: Optional[int] = None,
) -> None:
    cfg = _load_campaign(prod_dir)
    total = cfg.n_jobs
    statuses = _read_task_statuses(cfg)
    active = query_squeue(cfg.name)

    if jobs:
        targets = parse_job_range(jobs, total)
    else:
        targets = [
            tid for tid in range(total)
            if statuses.get(tid, {}).get("state") != "DONE" and tid not in active
        ]

    if not targets:
        console.print("[green]Nothing to retry — all tasks are DONE or active in SLURM.[/green]")
        return

    sbatch_path = cfg.output_dir / "run_array.sbatch"
    if not sbatch_path.exists():
        sbatch_path = generate_sbatch_script(cfg)

    eff_max_tasks = max_tasks if max_tasks is not None else cfg.slurm.max_array_size
    res = submit_task_chunks(
        cfg,
        sbatch_path,
        targets,
        chunk_size=eff_max_tasks,
        min_pass_rate=cfg.slurm.chunk_min_pass_rate,
        max_concurrent=cfg.slurm.max_concurrent,
        partition=queue,
        mem=mem,
        time_limit=time_limit,
        dry_run=dry_run,
    )
    if dry_run:
        console.print(f"[yellow][DRY-RUN Retry ({len(targets)} tasks, {len(res['chunks'])} chunk(s))][/yellow]", " ".join(res["cmd"]))
        if res["gate_cmd"]:
            console.print("  Gatekeeper:", " ".join(res["gate_cmd"]))
        return
    msg = f"[green]Resubmitted[/green] {len(targets)} tasks (chunk 1/{len(res['chunks'])}) as SLURM Job {res['job_id']} (--array={res['array_spec']}, offset={res['offset']})"
    if res["gatekeeper_job_id"]:
        msg += f" + chunk-gatekeeper={res['gatekeeper_job_id']}"
    console.print(msg)


@app.command()
def retry(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    jobs: Optional[str] = typer.Option(None, "--jobs", "--tasks", help="Explicit task IDs to retry"),
    mem: Optional[str] = typer.Option(None, "--mem", help="Override SLURM --mem"),
    time_limit: Optional[str] = typer.Option(None, "--time", help="Override SLURM --time"),
    queue: Optional[str] = typer.Option(None, "--queue", "--partition", help="Override SLURM partition"),
    max_tasks: Optional[int] = typer.Option(None, "--max-tasks", help="Max tasks per SLURM array chunk"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Re-submit FAILED or incomplete tasks."""
    _retry_impl(prod_dir, jobs, mem, time_limit, queue, dry_run, max_tasks=max_tasks)


@app.command()
def resubmit(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    jobs: Optional[str] = typer.Option(None, "--jobs", "--tasks"),
    mem: Optional[str] = typer.Option(None, "--mem"),
    time_limit: Optional[str] = typer.Option(None, "--time"),
    queue: Optional[str] = typer.Option(None, "--queue", "--partition"),
    max_tasks: Optional[int] = typer.Option(None, "--max-tasks", help="Max tasks per SLURM array chunk"),
    dry_run: bool = typer.Option(False, "--dry-run"),
) -> None:
    """Alias for retry."""
    _retry_impl(prod_dir, jobs, mem, time_limit, queue, dry_run, max_tasks=max_tasks)


@app.command()
def cancel(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    jobs: Optional[str] = typer.Option(None, "--jobs", "--tasks", help="Specific task IDs to cancel"),
) -> None:
    """Cancel active SLURM jobs for a campaign."""
    cfg = _load_campaign(prod_dir)
    ids = parse_job_range(jobs, cfg.n_jobs) if jobs else None
    cancelled = cancel_jobs(cfg.name, ids)
    console.print(f"[yellow]Cancelled[/yellow] {len(cancelled)} SLURM job(s) for {cfg.name}.")


@app.command()
def hold(prod_dir: Path = typer.Argument(..., help="Campaign output directory")) -> None:
    """Hold pending SLURM jobs for a campaign."""
    cfg = _load_campaign(prod_dir)
    jids = hold_or_release_jobs(cfg.name, "hold")
    console.print(f"[yellow]Held[/yellow] {len(jids)} SLURM job(s).")


@app.command()
def release(prod_dir: Path = typer.Argument(..., help="Campaign output directory")) -> None:
    """Release held SLURM jobs for a campaign."""
    cfg = _load_campaign(prod_dir)
    jids = hold_or_release_jobs(cfg.name, "release")
    console.print(f"[green]Released[/green] {len(jids)} SLURM job(s).")


@app.command()
def clean(
    prod_dir: Path = typer.Argument(..., help="Campaign output directory"),
    stage: str = typer.Option(..., "--stage", help="Stage to clean (also cleans downstream stages)"),
    jobs: Optional[str] = typer.Option(None, "--jobs", "--tasks", help="Specific task IDs to clean"),
) -> None:
    """Remove outputs for a stage and its downstream stages to force reprocessing."""
    cfg = _load_campaign(prod_dir)
    targets = parse_job_range(jobs, cfg.n_jobs) if jobs else list(range(cfg.n_jobs))
    stages_to_clean = downstream_stages(stage)
    removed = 0
    for tid in targets:
        for s in stages_to_clean:
            p = stage_output_path(cfg, s, tid)
            if p.exists():
                p.unlink()
                removed += 1
        st_file = cfg.output_dir / "status" / f"task_{tid:04d}.json"
        if st_file.exists():
            st_file.unlink()
    console.print(f"[yellow]Cleaned[/yellow] {removed} files across stages {stages_to_clean} for {len(targets)} tasks.")


@app.command()
def monitor(
    root_dir: Optional[Path] = typer.Argument(None, help="Campaign directory or root directory containing N campaigns (optional)"),
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host"),
    port: int = typer.Option(8060, "--port", "-p", help="HTTP port"),
    read_only: bool = typer.Option(False, "--read-only", help="Disable retry/cancel/hold/clean actions in UI"),
    dev_theme: bool = typer.Option(False, "--dev-theme", help="Enable Theme Studio tab for live color customization"),
    theme: Optional[Path] = typer.Option(None, "--theme", help="Path to exported theme JSON file to load on startup"),
) -> None:
    """Launch the BigPanDA-lite FastAPI Web UI."""
    from prodview import launch_monitor
    launch_monitor(
        root_dir=root_dir or Path.cwd(),
        host=host,
        port=port,
        read_only=read_only,
        dev_theme=dev_theme,
        theme_path=theme,
    )


if __name__ == "__main__":
    app()
