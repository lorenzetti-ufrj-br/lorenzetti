"""Application service for multi-campaign discovery, telemetry, logs, and SLURM actions."""

from collections import defaultdict
import json
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple

from production.config import CampaignConfig
from production.slurm import (
    cancel_jobs,
    compress_job_ids,
    generate_sbatch_script,
    hold_or_release_jobs,
    parse_job_range,
    query_squeue,
    submit_sbatch,
    submit_task_chunks,
)
from production.stages import downstream_stages, enabled_stages, stage_output_path
from ..domain.models import (
    ActionResponse,
    CampaignSummary,
    ErrorGroup,
    GlobalOverview,
    JobInfo,
    JobState,
    StageExecution,
    StageStats,
)


class MonitorService:
    """Reads campaign directories, status JSONs, logs, and live SLURM queue state."""

    def __init__(
        self,
        root_dir: Path,
        read_only: bool = False,
        squeue_ttl: float = 5.0,
        dev_theme: bool = False,
        theme_path: Optional[Path] = None,
    ) -> None:
        self.root_dir = Path(root_dir).resolve()
        self.read_only = read_only
        self.dev_theme = dev_theme
        self.theme_overrides: Dict[str, str] = {}
        if theme_path and Path(theme_path).is_file():
            try:
                raw_t = json.loads(Path(theme_path).read_text(encoding="utf-8"))
                self.theme_overrides = {str(k): str(v) for k, v in raw_t.items() if str(k).startswith("--")}
            except Exception:
                self.theme_overrides = {}
        self._squeue_ttl = squeue_ttl
        self._squeue_cache: Dict[str, Tuple[float, Dict[int, Tuple[str, str]]]] = {}

    def set_root_dir(self, new_root: Path) -> GlobalOverview:
        target = Path(new_root).expanduser().resolve()
        if not target.is_dir():
            raise FileNotFoundError(f"Directory not found: {target}")
        self.root_dir = target
        self._squeue_cache.clear()
        return self.get_global_overview()

    def browse_directory(self, path: Optional[str] = None) -> Dict[str, Any]:
        target = Path(path).expanduser().resolve() if path else self.root_dir
        if not target.is_dir():
            raise FileNotFoundError(f"Directory not found: {target}")

        entries: List[Dict[str, Any]] = []
        try:
            children = sorted(target.iterdir(), key=lambda p: p.name.lower())
        except PermissionError:
            children = []

        for child in children:
            if not child.is_dir() or child.name.startswith("."):
                continue
            is_camp = (child / "campaign.yaml").is_file()
            child_camps = 0
            if not is_camp:
                try:
                    child_camps = sum(
                        1 for sub in child.iterdir()
                        if sub.is_dir() and (sub / "campaign.yaml").is_file()
                    )
                except PermissionError:
                    child_camps = 0
            entries.append({
                "name": child.name,
                "path": str(child),
                "is_campaign": is_camp,
                "child_campaigns": child_camps,
            })

        return {
            "current": str(target),
            "parent": str(target.parent) if target.parent != target else None,
            "is_campaign": (target / "campaign.yaml").is_file(),
            "entries": entries,
        }

    def _is_single_campaign(self) -> bool:
        return (self.root_dir / "campaign.yaml").is_file()

    def discover_campaigns(self) -> Dict[str, CampaignConfig]:
        """Discover 1 campaign (if root_dir has campaign.yaml) or N child campaigns."""
        found: Dict[str, CampaignConfig] = {}
        if self._is_single_campaign():
            cfg = CampaignConfig.from_yaml(self.root_dir / "campaign.yaml")
            found[cfg.name] = cfg
            return found

        if not self.root_dir.exists():
            return found

        for child in sorted(self.root_dir.iterdir()):
            cfg_file = child / "campaign.yaml"
            if child.is_dir() and cfg_file.is_file():
                try:
                    cfg = CampaignConfig.from_yaml(cfg_file)
                    found[cfg.name] = cfg
                except Exception:
                    continue
        return found

    def _get_squeue(self, job_name: str) -> Dict[int, Tuple[str, str]]:
        now = time.time()
        cached = self._squeue_cache.get(job_name)
        if cached and (now - cached[0]) < self._squeue_ttl:
            return cached[1]
        data = query_squeue(job_name)
        self._squeue_cache[job_name] = (now, data)
        return data

    def _read_statuses(self, cfg: CampaignConfig) -> Dict[int, Dict[str, Any]]:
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

    def _read_campaign_state(self, cfg: CampaignConfig) -> Dict[str, Any]:
        sf = cfg.output_dir / "campaign_state.json"
        if sf.exists():
            try:
                return json.loads(sf.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _build_job_list(self, cfg: CampaignConfig) -> List[JobInfo]:
        total = cfg.n_jobs
        statuses = self._read_statuses(cfg)
        active = self._get_squeue(cfg.name)
        c_state = self._read_campaign_state(cfg)
        scout_total = int(c_state.get("scout_total") or c_state.get("scout_jobs") or 0)
        jobs: List[JobInfo] = []

        for tid in range(total):
            raw = statuses.get(tid)
            stages_map: Dict[str, StageExecution] = {}
            if raw:
                for sname, sinfo in raw.get("stages", {}).items():
                    stages_map[sname] = StageExecution(
                        name=sname,
                        status=str(sinfo.get("status", "PENDING")),
                        duration_s=float(sinfo.get("duration_s", 0.0)),
                        exit_code=sinfo.get("exit_code"),
                        reason=str(sinfo.get("reason", "")),
                        log=sinfo.get("log"),
                        output=sinfo.get("output"),
                        error_tail=sinfo.get("error_tail"),
                    )

            if raw and raw.get("state") == "DONE":
                jstate = JobState.DONE
            elif tid in active:
                sq_st = active[tid][0]
                jstate = JobState.RUNNING if sq_st == "RUNNING" else JobState.PENDING
            elif raw and raw.get("state") in ("FAILED", "RUNNING"):
                jstate = JobState.FAILED
            else:
                jstate = JobState.NOT_STARTED

            jobs.append(
                JobInfo(
                    task_id=tid,
                    state=jstate,
                    is_scout=(scout_total > 0 and tid < scout_total),
                    slurm_job_id=active[tid][1] if tid in active else (raw.get("slurm_job_id") if raw else None),
                    hostname=raw.get("hostname") if raw else None,
                    current_stage=raw.get("current_stage") if raw else None,
                    updated_at=raw.get("updated_at") if raw else None,
                    stages=stages_map,
                )
            )
        return jobs

    def get_campaign_summary(self, cfg: CampaignConfig) -> CampaignSummary:
        jobs = self._build_job_list(cfg)
        total = len(jobs)
        stages = enabled_stages(cfg)
        c_state = self._read_campaign_state(cfg)

        done = sum(1 for j in jobs if j.state == JobState.DONE)
        running = sum(1 for j in jobs if j.state == JobState.RUNNING)
        pending = sum(1 for j in jobs if j.state == JobState.PENDING)
        failed = sum(1 for j in jobs if j.state == JobState.FAILED)
        not_started = sum(1 for j in jobs if j.state == JobState.NOT_STARTED)

        stage_stats: List[StageStats] = []
        for s in stages:
            s_done = s_run = s_fail = 0
            times: List[float] = []
            for j in jobs:
                se = j.stages.get(s)
                if not se:
                    continue
                if se.status in ("DONE", "SKIPPED"):
                    s_done += 1
                    if se.duration_s > 0:
                        times.append(se.duration_s)
                elif se.status == "RUNNING":
                    s_run += 1
                elif se.status == "FAILED":
                    s_fail += 1
            stage_stats.append(
                StageStats(
                    name=s,
                    done=s_done,
                    running=s_run,
                    failed=s_fail,
                    remaining=total - s_done,
                    avg_duration_s=round(sum(times) / len(times), 2) if times else None,
                )
            )

        scout_total = c_state.get("scout_total") or c_state.get("scout_jobs")
        scout_passed = c_state.get("scout_passed")
        if scout_total and scout_passed is None:
            scout_passed = sum(1 for j in jobs[:int(scout_total)] if j.state == JobState.DONE)

        return CampaignSummary(
            name=cfg.name,
            path=str(cfg.output_dir),
            sample=cfg.sample,
            queue=cfg.slurm.partition,
            input_mode=cfg.input.mode,
            total_jobs=total,
            done=done,
            running=running,
            pending=pending,
            failed=failed,
            not_started=not_started,
            remaining=total - done,
            progress_pct=round(100.0 * done / max(1, total), 1),
            scout_status=c_state.get("scout_status"),
            scout_passed=scout_passed,
            scout_total=scout_total,
            stages=stage_stats,
        )

    def get_global_overview(self) -> GlobalOverview:
        campaigns = self.discover_campaigns()
        summaries = [self.get_campaign_summary(cfg) for cfg in campaigns.values()]
        return GlobalOverview(
            root_dir=str(self.root_dir),
            mode="single" if self._is_single_campaign() else "multi",
            read_only=self.read_only,
            dev_theme=self.dev_theme,
            theme_overrides=self.theme_overrides,
            total_campaigns=len(summaries),
            total_jobs=sum(s.total_jobs for s in summaries),
            done=sum(s.done for s in summaries),
            running=sum(s.running for s in summaries),
            pending=sum(s.pending for s in summaries),
            failed=sum(s.failed for s in summaries),
            remaining=sum(s.remaining for s in summaries),
            campaigns=summaries,
        )

    def get_campaign_or_raise(self, name: str) -> CampaignConfig:
        campaigns = self.discover_campaigns()
        if name not in campaigns:
            raise KeyError(f"Campaign '{name}' not found under {self.root_dir}")
        return campaigns[name]

    def get_jobs(
        self,
        name: str,
        state: Optional[str] = None,
        stage: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> Tuple[int, List[JobInfo]]:
        cfg = self.get_campaign_or_raise(name)
        jobs = self._build_job_list(cfg)
        if state:
            if state.lower() == "scout":
                jobs = [j for j in jobs if j.is_scout]
            else:
                jobs = [j for j in jobs if j.state.value.lower() == state.lower()]
        if stage:
            jobs = [
                j for j in jobs
                if j.current_stage == stage or (stage in j.stages and j.stages[stage].status == "FAILED")
            ]
        return len(jobs), jobs[offset: offset + limit]

    def get_job(self, name: str, task_id: int) -> JobInfo:
        cfg = self.get_campaign_or_raise(name)
        jobs = self._build_job_list(cfg)
        if task_id < 0 or task_id >= len(jobs):
            raise IndexError(f"task_id {task_id} out of range")
        return jobs[task_id]

    def get_job_log(self, name: str, task_id: int, stage: str) -> str:
        cfg = self.get_campaign_or_raise(name)
        tid = f"{task_id:04d}"
        log_path = cfg.output_dir / "logs" / "tasks" / f"task_{tid}" / f"{stage}.log"
        if log_path.exists():
            return log_path.read_text(encoding="utf-8", errors="replace")
        # Fallback to SLURM stdout log while stage is still starting/running
        slurm_dir = cfg.output_dir / "logs" / "slurm"
        if slurm_dir.exists():
            matches = sorted(slurm_dir.glob(f"slurm_*_{task_id}.out"), key=lambda p: p.stat().st_mtime, reverse=True)
            if matches:
                header = f"[Stage log '{stage}.log' not yet written — showing {matches[0].name}]\n\n"
                return header + matches[0].read_text(encoding="utf-8", errors="replace")
        return f"[No log found at {log_path}]"

    def get_errors(self, name: str) -> List[ErrorGroup]:
        cfg = self.get_campaign_or_raise(name)
        jobs = self._build_job_list(cfg)
        grouped: Dict[Tuple[str, str], List[Tuple[JobInfo, StageExecution]]] = defaultdict(list)
        for j in jobs:
            if j.state != JobState.FAILED:
                continue
            for sname, se in j.stages.items():
                if se.status == "FAILED":
                    grouped[(sname, se.reason or "unknown")].append((j, se))

        groups: List[ErrorGroup] = []
        for (sname, reason), items in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
            tids = [j.task_id for j, _ in items]
            hosts = sorted({j.hostname for j, _ in items if j.hostname})
            sample_se = items[0][1]
            groups.append(
                ErrorGroup(
                    stage=sname,
                    reason=reason,
                    count=len(items),
                    task_ids=tids,
                    compressed_ids=compress_job_ids(tids),
                    hostnames=hosts,
                    sample_log=sample_se.log,
                    sample_error_tail=sample_se.error_tail,
                )
            )
        return groups

    def get_config(self, name: str) -> Dict[str, Any]:
        cfg = self.get_campaign_or_raise(name)
        return {"parsed": cfg.to_dict(), "raw_yaml": cfg.raw_yaml}

    def _require_writable(self) -> None:
        if self.read_only:
            raise PermissionError("Monitor is running in --read-only mode.")

    def retry_campaign(
        self,
        name: str,
        jobs: Optional[str] = None,
        mem: Optional[str] = None,
        time_limit: Optional[str] = None,
        queue: Optional[str] = None,
    ) -> ActionResponse:
        self._require_writable()
        cfg = self.get_campaign_or_raise(name)
        job_list = self._build_job_list(cfg)
        if jobs:
            targets = parse_job_range(jobs, len(job_list))
        else:
            targets = [j.task_id for j in job_list if j.state in (JobState.FAILED, JobState.NOT_STARTED)]
        if not targets:
            return ActionResponse(ok=True, message="No failed or pending-to-submit jobs to retry.")
        sbatch_path = cfg.output_dir / "run_array.sbatch"
        if not sbatch_path.exists():
            sbatch_path = generate_sbatch_script(cfg)
        res = submit_task_chunks(
            cfg,
            sbatch_path,
            targets,
            chunk_size=cfg.slurm.max_array_size,
            min_pass_rate=cfg.slurm.chunk_min_pass_rate,
            max_concurrent=cfg.slurm.max_concurrent,
            partition=queue,
            mem=mem,
            time_limit=time_limit,
        )
        n_chunks = len(res["chunks"])
        msg = (
            f"Resubmitted {len(targets)} task(s) (chunk 1/{n_chunks}, offset={res['offset']}) "
            f"as SLURM job {res['job_id']} (--array={res['array_spec']})."
        )
        if res["gatekeeper_job_id"]:
            msg += f" Chained chunk-gatekeeper={res['gatekeeper_job_id']}."
        return ActionResponse(
            ok=True,
            message=msg,
            details={
                "job_id": res["job_id"],
                "gatekeeper_job_id": res["gatekeeper_job_id"],
                "chunks": n_chunks,
                "array": res["array_spec"],
                "cmd": " ".join(res["cmd"]),
            },
        )

    def cancel_campaign(self, name: str, jobs: Optional[str] = None) -> ActionResponse:
        self._require_writable()
        cfg = self.get_campaign_or_raise(name)
        ids = parse_job_range(jobs, cfg.n_jobs) if jobs else None
        cancelled = cancel_jobs(cfg.name, ids)
        return ActionResponse(
            ok=True,
            message=f"Cancelled {len(cancelled)} active SLURM job(s).",
            details={"cancelled": cancelled},
        )

    def hold_or_release(self, name: str, action: str) -> ActionResponse:
        self._require_writable()
        cfg = self.get_campaign_or_raise(name)
        jids = hold_or_release_jobs(cfg.name, action)
        return ActionResponse(
            ok=True,
            message=f"Executed scontrol {action} on {len(jids)} SLURM job(s).",
            details={"job_ids": jids},
        )

    def clean_stage(
        self,
        name: str,
        stage: str,
        jobs: Optional[str] = None,
        and_retry: bool = False,
    ) -> ActionResponse:
        self._require_writable()
        cfg = self.get_campaign_or_raise(name)
        targets = parse_job_range(jobs, cfg.n_jobs) if jobs else list(range(cfg.n_jobs))
        to_clean = downstream_stages(stage)
        removed = 0
        for tid in targets:
            for s in to_clean:
                p = stage_output_path(cfg, s, tid)
                if p.exists():
                    p.unlink()
                    removed += 1
            sf = cfg.output_dir / "status" / f"task_{tid:04d}.json"
            if sf.exists():
                sf.unlink()
        msg = f"Cleaned {removed} file(s) across {to_clean} for {len(targets)} task(s)."
        if and_retry:
            res = self.retry_campaign(name, jobs=compress_job_ids(targets))
            return ActionResponse(ok=res.ok, message=f"{msg} {res.message}", details=res.details)
        return ActionResponse(ok=True, message=msg, details={"removed": removed, "stages": to_clean})
