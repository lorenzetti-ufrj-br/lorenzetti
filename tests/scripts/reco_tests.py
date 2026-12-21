#!/usr/bin/env python3
"""
reco_tests.py — Modular end-to-end reconstruction & EDM validation runner.

Installed on $PATH via tests/CMakeLists.txt (available after `source build/lzt_setup.sh`).
"""

from pathlib import Path
from typing import List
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
    nov: int = typer.Option(5, "-n", "--nov", help="Number of signal events."),
    threads: int = typer.Option(2, "-nt", "--threads", help="Geant4 simulation threads."),
    output_dir: Path = typer.Option(
        Path("build/reco_tests_out"), "-o", "--output-dir", help="Shared output and log directory."
    ),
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

    selected = [k for k, v in STAGES.items() if v.in_all] if stages == ["all"] else stages
    output_dir.mkdir(parents=True, exist_ok=True)
    ctx = RunContext(detector=detector, version=version, nov=nov, threads=threads, out_dir=output_dir)

    summary = Table(title=f"Lorenzetti Reco Tests ({detector} v{version}, nov={nov})")
    summary.add_column("Stage", style="cyan")
    summary.add_column("Status")
    summary.add_column("Time (s)", justify="right")

    for name in selected:
        if name not in STAGES:
            console.print(f"[bold red]Unknown stage '{name}'.[/] Run `reco_tests.py --list-stages`.")
            raise typer.Exit(2)
        t0 = time.perf_counter()
        try:
            STAGES[name].callback(ctx)
            summary.add_row(name, "[bold green]PASS[/]", f"{time.perf_counter() - t0:.2f}")
        except Exception as exc:
            summary.add_row(name, "[bold red]FAIL[/]", f"{time.perf_counter() - t0:.2f}")
            console.print(summary)
            console.print(f"[bold red]Stage '{name}' failed:[/] {exc}")
            raise typer.Exit(1)

    console.print(summary)


if __name__ == "__main__":
    app()
