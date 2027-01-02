"""Stage registry, output path mapping, and CLI command builders."""

from pathlib import Path
import shlex
from typing import List
from .config import CampaignConfig, StageConfig

STAGE_ORDER: List[str] = [
    "gen",
    "simu",
    "merge",
    "digit",
    "reco",
    "ntuple",
    "parquet",
    "monitoring",
]

# Maps input.tier -> which stage produces that tier (used when input.mode == 'directory')
TIER_TO_PRODUCER = {
    "evt": "gen",
    "hit": "simu",
    "hit_merged": "merge",
    "esd": "digit",
    "aod": "reco",
}


def enabled_stages(cfg: CampaignConfig) -> List[str]:
    """Return ordered list of enabled stage names."""
    return [s for s in STAGE_ORDER if cfg.stages.get(s) and cfg.stages[s].enabled]


def downstream_stages(stage_name: str) -> List[str]:
    """Return stage_name and all stages that depend on it."""
    if stage_name not in STAGE_ORDER:
        raise ValueError(f"Unknown stage '{stage_name}'")
    idx = STAGE_ORDER.index(stage_name)
    return STAGE_ORDER[idx:]


def stage_output_path(cfg: CampaignConfig, stage_name: str, task_id: int) -> Path:
    """Return canonical output file path for a given stage and task_id."""
    tid = f"{task_id:04d}"
    s = cfg.sample
    mapping = {
        "gen":        cfg.output_dir / "data" / "evt"        / f"{s}.EVT.{tid}.root",
        "simu":       cfg.output_dir / "data" / "hit"        / f"{s}.HIT.{tid}.root",
        "merge":      cfg.output_dir / "data" / "hit_merged" / f"{s}.HIT_Merged.{tid}.root",
        "digit":      cfg.output_dir / "data" / "esd"        / f"{s}.ESD.{tid}.root",
        "reco":       cfg.output_dir / "data" / "aod"        / f"{s}.AOD.{tid}.root",
        "ntuple":     cfg.output_dir / "data" / "ntuple"     / f"{s}.NTUPLE.{tid}.root",
        "parquet":    cfg.output_dir / "data" / "parquet"    / f"{s}.{tid}.parquet",
        "monitoring": cfg.output_dir / "data" / "monitoring" / f"{s}.MON.{tid}.root",
    }
    if stage_name not in mapping:
        raise ValueError(f"Unknown stage '{stage_name}'")
    return mapping[stage_name]


def resolve_stage_input(cfg: CampaignConfig, stage_name: str, task_id: int) -> Path:
    """Resolve input file for a stage, supporting both 'generate' and 'directory' modes."""
    merge_enabled = bool(cfg.stages.get("merge") and cfg.stages["merge"].enabled)

    # Check if this stage consumes directly from input.mode == 'directory'
    if cfg.input.mode == "directory" and cfg.input.tier:
        tier = cfg.input.tier.lower()
        producer = TIER_TO_PRODUCER.get(tier)
        upstream_map = {
            "simu": "gen",
            "merge": "simu",
            "digit": "merge" if merge_enabled else "simu",
            "reco": "digit",
            "ntuple": "reco",
            "parquet": "reco",
            "monitoring": "reco",
        }
        if upstream_map.get(stage_name) == producer:
            manifest = cfg.load_manifest()
            files = manifest if manifest else cfg.discover_input_files()
            if task_id >= len(files):
                raise IndexError(f"task_id={task_id} out of range for {len(files)} input files")
            return Path(files[task_id])

    if stage_name == "simu":
        return stage_output_path(cfg, "gen", task_id)
    if stage_name == "merge":
        return stage_output_path(cfg, "simu", task_id)
    if stage_name == "digit":
        return stage_output_path(cfg, "merge" if merge_enabled else "simu", task_id)
    if stage_name == "reco":
        return stage_output_path(cfg, "digit", task_id)
    if stage_name in ("ntuple", "parquet", "monitoring"):
        return stage_output_path(cfg, "reco", task_id)

    raise ValueError(f"Stage '{stage_name}' has no upstream input")


def _append_hooks_and_args(cmd: List[str], sc: StageConfig) -> None:
    if sc.pre_init:
        cmd += ["--pre-init", sc.pre_init]
    if sc.pre_exec:
        cmd += ["--pre-exec", sc.pre_exec]
    if sc.post_exec:
        cmd += ["--post-exec", sc.post_exec]
    if sc.job_file:
        cmd += ["--job-file", sc.job_file]
    if sc.extra_args:
        cmd += shlex.split(sc.extra_args)


def build_stage_command(cfg: CampaignConfig, stage_name: str, task_id: int) -> List[str]:
    """Construct the exact Lorenzetti CLI invocation for a stage and task_id."""
    sc = cfg.stages[stage_name]
    out = str(stage_output_path(cfg, stage_name, task_id))
    nov = cfg.events_for_task(task_id)
    seed = cfg.base_seed + task_id
    threads = sc.threads or cfg.slurm.cpus_per_task

    if stage_name == "gen":
        cmd = [
            sc.script or "gen_zee.py",
            "-o", out,
            "--nov", str(nov),
            "--seed", str(seed),
            "-nw", "1",
        ]
    elif stage_name == "simu":
        inp = str(resolve_stage_input(cfg, "simu", task_id))
        cmd = ["simu_trf.py", "-i", inp, "-o", out, "-nt", str(threads)]
        if sc.detector:
            cmd += ["--detector", sc.detector]
        if sc.version is not None:
            cmd += ["--version", str(sc.version)]
    elif stage_name == "merge":
        inp = str(resolve_stage_input(cfg, "merge", task_id))
        if sc.pileup_files:
            pileup_spec = sc.pileup_files
        elif sc.pileup_dir:
            pileup_spec = str(Path(sc.pileup_dir) / sc.pileup_pattern)
        else:
            raise ValueError("merge stage requires 'pileup_dir' or 'pileup_files'")
        cmd = [
            "merge_trf.py",
            "-i", inp,
            "-o", out,
            "--pileup-files", pileup_spec,
            "--pileup-avg", str(sc.pileup_avg if sc.pileup_avg is not None else 0.0),
        ]
    elif stage_name == "digit":
        inp = str(resolve_stage_input(cfg, "digit", task_id))
        cmd = ["digit_trf.py", "-i", inp, "-o", out]
    elif stage_name == "reco":
        inp = str(resolve_stage_input(cfg, "reco", task_id))
        cmd = ["reco_trf.py", "-i", inp, "-o", out]
    elif stage_name == "ntuple":
        inp = str(resolve_stage_input(cfg, "ntuple", task_id))
        cmd = ["ntuple_trf.py", "-i", inp, "-o", out]
    elif stage_name == "parquet":
        inp = str(resolve_stage_input(cfg, "parquet", task_id))
        cmd = ["parquet_trf.py", "-i", inp, "-o", out]
    elif stage_name == "monitoring":
        inp = str(resolve_stage_input(cfg, "monitoring", task_id))
        cmd = ["monitoring_trf.py", "-i", inp, "-o", out]
    else:
        raise ValueError(f"Unknown stage '{stage_name}'")

    _append_hooks_and_args(cmd, sc)
    if "-v" not in cmd and "--verbose" not in cmd:
        cmd.append("-v")
    return cmd
