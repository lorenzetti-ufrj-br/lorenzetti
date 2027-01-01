"""Pure Pydantic domain models (zero I/O) for the Production Monitor."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class JobState(str, Enum):
    DONE = "DONE"
    RUNNING = "RUNNING"
    PENDING = "PENDING"
    FAILED = "FAILED"
    NOT_STARTED = "NOT_STARTED"


class StageExecution(BaseModel):
    name: str
    status: str = "PENDING"
    duration_s: float = 0.0
    exit_code: Optional[int] = None
    reason: str = ""
    log: Optional[str] = None
    output: Optional[str] = None
    error_tail: Optional[str] = None


class JobInfo(BaseModel):
    task_id: int
    state: JobState = JobState.NOT_STARTED
    is_scout: bool = False
    slurm_job_id: Optional[str] = None
    hostname: Optional[str] = None
    current_stage: Optional[str] = None
    updated_at: Optional[str] = None
    stages: Dict[str, StageExecution] = Field(default_factory=dict)


class StageStats(BaseModel):
    name: str
    done: int = 0
    running: int = 0
    failed: int = 0
    remaining: int = 0
    avg_duration_s: Optional[float] = None


class ErrorGroup(BaseModel):
    stage: str
    reason: str
    count: int
    task_ids: List[int] = Field(default_factory=list)
    compressed_ids: str = ""
    hostnames: List[str] = Field(default_factory=list)
    sample_log: Optional[str] = None
    sample_error_tail: Optional[str] = None


class CampaignSummary(BaseModel):
    name: str
    path: str
    sample: str
    queue: str
    input_mode: str
    total_jobs: int
    done: int = 0
    running: int = 0
    pending: int = 0
    failed: int = 0
    not_started: int = 0
    remaining: int = 0
    progress_pct: float = 0.0
    scout_status: Optional[str] = None
    scout_passed: Optional[int] = None
    scout_total: Optional[int] = None
    stages: List[StageStats] = Field(default_factory=list)


class GlobalOverview(BaseModel):
    root_dir: str
    mode: str  # 'multi' | 'single'
    read_only: bool = False
    dev_theme: bool = False
    theme_overrides: Dict[str, str] = Field(default_factory=dict)
    total_campaigns: int = 0
    total_jobs: int = 0
    done: int = 0
    running: int = 0
    pending: int = 0
    failed: int = 0
    remaining: int = 0
    campaigns: List[CampaignSummary] = Field(default_factory=list)


class RetryRequest(BaseModel):
    jobs: Optional[str] = None
    mem: Optional[str] = None
    time: Optional[str] = None
    queue: Optional[str] = None


class CancelRequest(BaseModel):
    jobs: Optional[str] = None


class CleanRequest(BaseModel):
    stage: str
    jobs: Optional[str] = None
    and_retry: bool = False


class ActionResponse(BaseModel):
    ok: bool
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)
