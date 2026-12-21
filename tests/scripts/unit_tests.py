#!/usr/bin/env python3
"""
unit_tests.py — Discovers and runs all package unit tests across the Lorenzetti repository.

Installed on $PATH via tests/CMakeLists.txt (available after `source build/lzt_setup.sh`).
"""

from pathlib import Path
import subprocess
import sys
import time

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(add_completion=False, help="Run all Lorenzetti package unit tests.")
console = Console()

SEARCH_ROOTS = ("events", "geometry", "kernel", "magfield", "reconstruction", "tools", "visualizer")


@app.command()
def main(
    repo_root: Path = typer.Option(Path("."), "--root", help="Repository root directory."),
    fail_fast: bool = typer.Option(False, "-x", "--fail-fast", help="Stop on first failing test file."),
) -> None:
    test_files = []
    for sub in SEARCH_ROOTS:
        base = repo_root / sub
        if base.is_dir():
            test_files.extend(sorted(base.rglob("test_*.py")))

    table = Table(title=f"Lorenzetti Unit Tests ({len(test_files)} suites)")
    table.add_column("Test File", style="cyan")
    table.add_column("Status")
    table.add_column("Time (s)", justify="right")

    failures = []
    for tf in test_files:
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, str(tf), "-v"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        dt = time.perf_counter() - t0
        if proc.returncode == 0:
            table.add_row(str(tf), "[bold green]PASS[/]", f"{dt:.2f}")
        else:
            table.add_row(str(tf), "[bold red]FAIL[/]", f"{dt:.2f}")
            failures.append((tf, proc.stdout))
            if fail_fast:
                break

    console.print(table)
    if failures:
        for tf, out in failures:
            console.print(f"\n[bold red]--- Failure output: {tf} ---[/]")
            console.print("\n".join(out.splitlines()[-30:]))
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
