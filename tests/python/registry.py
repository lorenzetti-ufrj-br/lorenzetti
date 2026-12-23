"""Stage callback registry and subprocess runner for Lorenzetti reconstruction tests."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple
import subprocess


@dataclass(frozen=True)
class RunContext:
    """Immutable execution context shared across all stages."""

    detector: str
    version: int
    nov: int
    threads: int
    out_dir: Path
    seed: int = 512
    update_ref: bool = False
    review_ref: bool = False

    def path(self, filename: str) -> Path:
        """Return the full artifact path inside the run output directory."""
        return self.out_dir / filename


@dataclass(frozen=True)
class StageSpec:
    """Metadata and callback for a registered test stage."""

    name: str
    callback: Callable[[RunContext], None]
    deps: Tuple[str, ...] = ()
    in_all: bool = True
    description: str = ""


STAGES: Dict[str, StageSpec] = {}


def stage(
    name: str,
    *,
    deps: Tuple[str, ...] = (),
    in_all: bool = True,
    desc: str = "",
):
    """Decorator registering a stage callback into STAGES."""

    def _decorator(fn: Callable[[RunContext], None]):
        STAGES[name] = StageSpec(
            name=name,
            callback=fn,
            deps=deps,
            in_all=in_all,
            description=desc or (fn.__doc__ or "").strip(),
        )
        return fn

    return _decorator


def run_cmd(cmd: List[str], ctx: RunContext, stage_name: str) -> None:
    """Execute a Lorenzetti CLI command and persist stdout/stderr to logs/<stage>.log."""
    log_dir = ctx.out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (log_dir / f"{stage_name}.log").write_text(proc.stdout, encoding="utf-8")
    if proc.returncode != 0:
        tail = "\n".join(proc.stdout.splitlines()[-30:])
        raise RuntimeError(
            f"Stage '{stage_name}' failed (rc={proc.returncode}): {' '.join(cmd)}\n"
            f"--- Log tail ---\n{tail}"
        )
