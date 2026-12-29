#!/usr/bin/env python3
"""
reco_tests.py — Modular end-to-end reconstruction & EDM validation runner.

Installed on $PATH via tests/CMakeLists.txt (available after `source build/lzt_setup.sh`).
"""

from pathlib import Path
from typing import List
import os
import time

import typer
from rich.console import Console
from rich.table import Table

from lzt_tests.registry import RunContext, STAGES
import lzt_tests.stages  # noqa: F401 - populates STAGES

app = typer.Typer(add_completion=False, help="Lorenzetti modular reconstruction test suite.")
console = Console()


@app.command()
def main(
    stages: List[str] = typer.Option(
        ["all"], "-s", "--stage", help="Stage name(s) to execute, or 'all' for the full pipeline."
    ),
    detector: str = typer.Option("GALTIC", "-d", "--detector", help="Detector geometry name."),
    version: int = typer.Option(2, "-v", "--version", help="Detector geometry version."),
    sample: str = typer.Option("zee", "--sample", help="Physics sample ('zee' or 'jf17')."),
    nov: int = typer.Option(10, "-n", "--nov", help="Number of signal events."),
    threads: int = typer.Option(0, "-nt", "--threads", help="Geant4 threads (0 = auto-detect all CPU cores)."),
    seed: int = typer.Option(512, "--seed", help="Fixed random seed for reproducible physics validation."),
    output_dir: Path = typer.Option(
        Path("build/reco_tests_out"), "-o", "--output-dir", help="Shared output and log directory."
    ),
    review: bool = typer.Option(False, "--review", help="Interactively review PhysVal diff and optionally update reference."),
    update_ref: bool = typer.Option(False, "--update-ref", help="Non-interactively overwrite PhysVal reference JSON."),
    list_stages: bool = typer.Option(False, "--list-stages", help="List all registered stages and exit."),
) -> None:
    if list_stages:
        tbl = Table(title="Registered Lorenzetti Reco Test Stages")
        tbl.add_column("Stage", style="cyan")
        tbl.add_column("In 'all'")
        tbl.add_column("Dependencies")
        tbl.add_column("Description")
        for spec in STAGES.values():
            tbl.add_row(spec.name, "yes" if spec.in_all else "no", ", ".join(spec.deps) or "-", spec.description)
        console.print(tbl)
        raise typer.Exit(0)

    resolved_threads = threads if threads > 0 else max(1, os.cpu_count() or 2)
    if nov > 0:
        resolved_threads = min(resolved_threads, nov)
    selected = [k for k, v in STAGES.items() if v.in_all] if stages == ["all"] else stages
    output_dir.mkdir(parents=True, exist_ok=True)
    ctx = RunContext(
        detector=detector,
        version=version,
        nov=nov,
        threads=resolved_threads,
        out_dir=output_dir,
        sample=sample.lower(),
        seed=seed,
        update_ref=update_ref,
        review_ref=review,
    )

    total = len(selected)
    console.print(
        f"[bold]Running {total} stage(s) ({detector} v{version}, sample={ctx.sample_prefix}, nov={nov}, threads={resolved_threads}, out={output_dir})[/]"
    )

    summary = Table(title=f"Lorenzetti Reco Tests ({detector} v{version}, {ctx.sample_prefix}, nov={nov})")
    summary.add_column("Stage", style="cyan")
    summary.add_column("Status")
    summary.add_column("Time (s)", justify="right")

    t_all = time.perf_counter()
    for idx, name in enumerate(selected, start=1):
        if name not in STAGES:
            console.print(f"[bold red]Unknown stage '{name}'.[/] Run `reco_tests.py --list-stages`.")
            raise typer.Exit(2)
        spec = STAGES[name]
        console.print(f"\n[bold][{idx:2d}/{total}] ▶ [cyan]{name}[/] — {spec.description}[/]")
        t0 = time.perf_counter()
        try:
            spec.callback(ctx)
            dt = time.perf_counter() - t0
            console.print(f"[dim][{idx:2d}/{total}][/] [bold green]PASS[/] [cyan]{name}[/] ({dt:.2f}s)")
            summary.add_row(name, "[bold green]PASS[/]", f"{dt:.2f}")
        except Exception as exc:
            dt = time.perf_counter() - t0
            console.print(f"[dim][{idx:2d}/{total}][/] [bold red]FAIL[/] [cyan]{name}[/] ({dt:.2f}s)")
            summary.add_row(name, "[bold red]FAIL[/]", f"{dt:.2f}")
            console.print(summary)
            console.print(f"[bold red]Stage '{name}' failed:[/] {exc}")
            raise typer.Exit(1)

    console.print(summary)
    console.print(f"[bold green]All {total} stage(s) passed[/] in {time.perf_counter() - t_all:.2f}s")


if __name__ == "__main__":
    app()
