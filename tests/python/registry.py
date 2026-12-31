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
    sample: str = "zee"
    seed: int = 512
    update_ref: bool = False
    review_ref: bool = False

    @property
    def sample_prefix(self) -> str:
        """Return canonical filename prefix ('Zee' or 'JF17') for the active sample."""
        return "JF17" if self.sample.lower() == "jf17" else "Zee"

    def path(self, filename: str) -> Path:
        """Return the full artifact path inside the run output directory."""
        return self.out_dir / filename

    def sample_file(self, tier: str) -> Path:
        """Return `<out_dir>/<Sample>.<tier>.root` (e.g. Zee.AOD.root or JF17.AOD.root)."""
        return self.path(f"{self.sample_prefix}.{tier}.root")

    def sample_dir(self, tier: str) -> Path:
        """Return chunk directory `<out_dir>/<Sample>_<tier>` for parallel file_parallel_job stages."""
        return self.path(f"{self.sample_prefix}_{tier}")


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


def run_cmd(cmd: List[str], ctx: RunContext, stage_name: str, add_verbose: bool = True) -> None:
    """Execute a CLI command (appending -v by default), streaming output live and saving logs/<stage>.log."""
    log_dir = ctx.out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"{stage_name}.log"
    full_cmd = list(cmd) + (["-v"] if add_verbose and "-v" not in cmd else [])
    print(f"  $ {' '.join(full_cmd)}", flush=True)
    lines: List[str] = []
    with subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    ) as proc:
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line, end="", flush=True)
            lines.append(line)
        rc = proc.wait()
    log_file.write_text("".join(lines), encoding="utf-8")
    if rc != 0:
        tail = "".join(lines[-30:])
        raise RuntimeError(
            f"Stage '{stage_name}' failed (rc={rc}): {' '.join(full_cmd)}\n"
            f"--- Log tail ---\n{tail}"
        )
