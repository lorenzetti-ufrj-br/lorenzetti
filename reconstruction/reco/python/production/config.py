"""Typed campaign configuration and YAML presets for SLURM productions."""

from dataclasses import dataclass, field
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml


@dataclass
class InputConfig:
    """Input partitioning mode: 'generate' (from scratch) or 'directory' (existing tier)."""

    mode: str = "generate"          # 'generate' | 'directory'
    nov_total: int = 100000
    events_per_job: int = 100
    tier: Optional[str] = None      # 'evt' | 'hit' | 'esd' | 'aod'
    dir: Optional[str] = None
    pattern: str = "*.root"


@dataclass
class StageConfig:
    """Per-stage execution options, lifecycle hooks, and extra CLI arguments."""

    enabled: bool = True
    script: Optional[str] = None
    detector: Optional[str] = None
    version: Optional[int] = None
    threads: Optional[int] = None
    pre_init: Optional[str] = None
    pre_exec: Optional[str] = None
    post_exec: Optional[str] = None
    job_file: Optional[str] = None
    pileup_dir: Optional[str] = None
    pileup_pattern: str = "*.HIT.*.root"
    pileup_files: Optional[str] = None
    pileup_avg: Optional[float] = None
    extra_args: str = ""


@dataclass
class SlurmConfig:
    """SLURM scheduler resource and queue configuration."""

    partition: str = "xyz"
    cpus_per_task: int = 4
    mem: str = "8G"
    time: str = "02:00:00"
    max_concurrent: Optional[int] = 100
    max_array_size: int = 1000
    chunk_min_pass_rate: float = 0.8
    extra_sbatch: List[str] = field(default_factory=list)


@dataclass
class ContainerConfig:
    """Singularity/Apptainer container runtime configuration."""

    image: str = ""
    build_dir: str = ""
    binds: List[str] = field(default_factory=list)


@dataclass
class ScoutConfig:
    """PanDA-inspired Scout / Auto-Scout configuration."""

    enabled: bool = False
    n_jobs: int = 5
    min_pass_rate: float = 0.8


@dataclass
class CampaignConfig:
    """Complete declarative specification of a Lorenzetti SLURM campaign."""

    name: str
    output_dir: Path
    sample: str = "Zee"
    base_seed: int = 512
    run_number: int = 20261229
    input: InputConfig = field(default_factory=InputConfig)
    slurm: SlurmConfig = field(default_factory=SlurmConfig)
    container: ContainerConfig = field(default_factory=ContainerConfig)
    scout: ScoutConfig = field(default_factory=ScoutConfig)
    stages: Dict[str, StageConfig] = field(default_factory=dict)
    raw_yaml: str = ""

    @property
    def manifest_path(self) -> Path:
        return self.output_dir / "manifest.json"

    def load_manifest(self) -> List[str]:
        if self.manifest_path.exists():
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            return list(data.get("files", []))
        return []

    def discover_input_files(self) -> List[str]:
        if self.input.mode != "directory":
            return []
        if not self.input.dir:
            raise ValueError("input.dir is required when input.mode == 'directory'")
        base = Path(self.input.dir)
        files = sorted(str(p.resolve()) for p in base.glob(self.input.pattern) if p.is_file())
        return files

    @property
    def n_jobs(self) -> int:
        if self.input.mode == "directory":
            manifest = self.load_manifest()
            if manifest:
                return len(manifest)
            return len(self.discover_input_files())
        if self.input.events_per_job <= 0:
            raise ValueError("input.events_per_job must be > 0")
        return max(1, math.ceil(self.input.nov_total / self.input.events_per_job))

    def events_for_task(self, task_id: int) -> int:
        if self.input.mode != "generate":
            return 1
        start = task_id * self.input.events_per_job
        return min(self.input.events_per_job, max(0, self.input.nov_total - start))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "output_dir": str(self.output_dir),
            "sample": self.sample,
            "base_seed": self.base_seed,
            "run_number": self.run_number,
            "n_jobs": self.n_jobs,
            "input": self.input.__dict__,
            "slurm": self.slurm.__dict__,
            "container": self.container.__dict__,
            "scout": self.scout.__dict__,
            "stages": {k: v.__dict__ for k, v in self.stages.items()},
        }

    @classmethod
    def from_yaml(cls, path: Path) -> "CampaignConfig":
        text = path.read_text(encoding="utf-8")
        raw = yaml.safe_load(text) or {}
        inp_raw = dict(raw.get("input", {}))
        # Allow top-level nov_total/events_per_job fallback for convenience
        if "nov_total" in raw and "nov_total" not in inp_raw:
            inp_raw["nov_total"] = raw["nov_total"]
        if "events_per_job" in raw and "events_per_job" not in inp_raw:
            inp_raw["events_per_job"] = raw["events_per_job"]

        stages_raw = raw.get("stages", {})
        stages = {k: StageConfig(**(v or {})) for k, v in stages_raw.items()}

        container_cfg = ContainerConfig(**(raw.get("container", {}) or {}))
        raw_bd = (container_cfg.build_dir or "").strip()
        if not raw_bd or raw_bd.lower() == "auto":
            env_bd = os.environ.get("LORENZETTI_BUILD_DIR", "").strip()
            if env_bd:
                container_cfg.build_dir = str(Path(env_bd).resolve())
        else:
            container_cfg.build_dir = os.path.expandvars(raw_bd)

        raw_out = Path(os.path.expandvars(str(raw["output_dir"])))
        if not raw_out.is_absolute() and (
            (path.parent / "status").exists() or (path.parent / "run_array.sbatch").exists()
        ):
            raw_out = path.parent.resolve()

        return cls(
            name=str(raw["name"]),
            output_dir=raw_out,
            sample=str(raw.get("sample", "Zee")),
            base_seed=int(raw.get("base_seed", 512)),
            run_number=int(raw.get("run_number", 20261229)),
            input=InputConfig(**inp_raw),
            slurm=SlurmConfig(**(raw.get("slurm", {}) or {})),
            container=container_cfg,
            scout=ScoutConfig(**(raw.get("scout", {}) or {})),
            stages=stages,
            raw_yaml=text,
        )


def render_preset_yaml(preset: str = "full") -> str:
    """Return a ready-to-edit YAML campaign template for the chosen preset."""
    presets: Dict[str, str] = {
        "full": """name: mc26_zee_100k_galtic_v2
output_dir: /mnt/shared/productions/mc26_zee_100k_galtic_v2
sample: Zee
base_seed: 512
run_number: 20261229

input:
  mode: generate
  nov_total: 100000
  events_per_job: 100

slurm:
  partition: xyz
  cpus_per_task: 4
  mem: 8G
  time: "02:00:00"
  max_concurrent: 100
  extra_sbatch: []

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/user/lorenzetti/build
  binds:
    - /mnt/shared:/mnt/shared

scout:
  enabled: false
  n_jobs: 5
  min_pass_rate: 0.8

stages:
  gen:        { enabled: true,  script: gen_zee.py, extra_args: "--eta-max 2.5" }
  simu:       { enabled: true,  detector: GALTIC, version: 2, extra_args: "--enable-magnetic-field" }
  merge:      { enabled: false }
  digit:      { enabled: true }
  reco:       { enabled: true,  extra_args: "--filter-by-sigma --sigma-threshold 2.0" }
  ntuple:     { enabled: true }
  parquet:    { enabled: true }
  monitoring: { enabled: false }
""",
        "pileup": """name: mc26_zee_mu60_hit_to_ntuple
output_dir: /mnt/shared/productions/mc26_zee_mu60_hit_to_ntuple
sample: Zee
base_seed: 1024

input:
  mode: directory
  tier: hit
  dir: /mnt/shared/productions/mc26_zee_100k/data/hit
  pattern: "*.HIT.*.root"

slurm:
  partition: xyz
  cpus_per_task: 2
  mem: 8G
  time: "01:30:00"
  max_concurrent: 100

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/user/lorenzetti/build
  binds:
    - /mnt/shared:/mnt/shared

stages:
  gen:        { enabled: false }
  simu:       { enabled: false }
  merge:
    enabled: true
    pileup_dir: /mnt/shared/productions/mc26_minbias_hits/data/hit
    pileup_pattern: "*.HIT.*.root"
    pileup_avg: 60.0
    extra_args: "--pileup-sigma 0.0"
  digit:      { enabled: true }
  reco:       { enabled: true, extra_args: "--filter-by-sigma --sigma-threshold 2.0" }
  ntuple:     { enabled: true }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
""",
        "evt2hit": """name: mc26_evt_to_hit_galtic_v2
output_dir: /mnt/shared/productions/mc26_evt_to_hit_galtic_v2
sample: Zee

input:
  mode: directory
  tier: evt
  dir: /mnt/shared/productions/mc26_evt/data/evt
  pattern: "*.EVT.*.root"

slurm:
  partition: xyz
  cpus_per_task: 8
  mem: 8G
  time: "02:00:00"
  max_concurrent: 50

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/user/lorenzetti/build
  binds:
    - /mnt/shared:/mnt/shared

stages:
  gen:        { enabled: false }
  simu:       { enabled: true, detector: GALTIC, version: 2, extra_args: "--enable-magnetic-field" }
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: false }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
""",
        "aod2flat": """name: mc26_aod_to_flat
output_dir: /mnt/shared/productions/mc26_aod_to_flat
sample: Zee

input:
  mode: directory
  tier: aod
  dir: /mnt/shared/productions/mc26_zee_100k/data/aod
  pattern: "*.AOD.*.root"

slurm:
  partition: xyz
  cpus_per_task: 1
  mem: 4G
  time: "00:30:00"
  max_concurrent: 200

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/user/lorenzetti/build
  binds:
    - /mnt/shared:/mnt/shared

stages:
  gen:        { enabled: false }
  simu:       { enabled: false }
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: true }
  parquet:    { enabled: true }
  monitoring: { enabled: true }
""",
        "minbias": """name: mc26_minbias_10k_galtic_v2
output_dir: /mnt/shared/productions/mc26_minbias_10k_galtic_v2
sample: MinBias
base_seed: 2048
run_number: 20261229

input:
  mode: generate
  nov_total: 10000
  events_per_job: 50

slurm:
  partition: xyz
  cpus_per_task: 8
  mem: 8G
  time: "02:00:00"
  max_concurrent: 50

container:
  image: /mnt/shared/images/lorenzetti_latest.sif
  build_dir: /home/user/lorenzetti/build
  binds:
    - /mnt/shared:/mnt/shared

stages:
  gen:
    enabled: true
    script: gen_minbias.py
    extra_args: "--pileup-per-bunch-crossing 1.0 --bc-id-start 0 --bc-id-end 0"
  simu:
    enabled: true
    detector: GALTIC
    version: 2
    extra_args: "--save-all-hits --enable-magnetic-field"
  merge:      { enabled: false }
  digit:      { enabled: false }
  reco:       { enabled: false }
  ntuple:     { enabled: false }
  parquet:    { enabled: false }
  monitoring: { enabled: false }
""",
    }
    if preset not in presets:
        raise ValueError(f"Unknown preset '{preset}'. Choose from: {', '.join(presets)}")
    return presets[preset]
