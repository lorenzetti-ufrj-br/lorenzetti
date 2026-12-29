#!/usr/bin/env python3
"""
unit_tests.py — Discovers and runs all package unit tests across the Lorenzetti repository.

Installed on $PATH via tests/CMakeLists.txt (available after `source build/lzt_setup.sh`).
"""

from pathlib import Path
from typing import Optional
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
    markdown: Optional[Path] = typer.Option(None, "--markdown", help="Optional Markdown summary output path."),
) -> None:
    test_files = []
    for sub in SEARCH_ROOTS:
        base = repo_root / sub
        if base.is_dir():
            test_files.extend(sorted(base.rglob("test_*.py")))

    total = len(test_files)
    console.print(f"[bold]Running {total} Lorenzetti unit test suites...[/]")

    table = Table(title=f"Lorenzetti Unit Tests Summary ({total} suites)")
    table.add_column("Test File", style="cyan")
    table.add_column("Status")
    table.add_column("Time (s)", justify="right")

    failures = []
    t_all = time.perf_counter()
    for idx, tf in enumerate(test_files, start=1):
        console.print(f"[dim][{idx:2d}/{total}][/] Running [cyan]{tf}[/] ... ", end="", highlight=False)
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, str(tf), "-v"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        dt = time.perf_counter() - t0
        if proc.returncode == 0:
            console.print(f"[bold green]PASS[/] ({dt:.2f}s)")
            table.add_row(str(tf), "[bold green]PASS[/]", f"{dt:.2f}")
        else:
            console.print(f"[bold red]FAIL[/] ({dt:.2f}s)")
            table.add_row(str(tf), "[bold red]FAIL[/]", f"{dt:.2f}")
            failures.append((tf, proc.stdout))
            if fail_fast:
                break

    passed = total - len(failures)
    elapsed = time.perf_counter() - t_all
    console.print(table)
    console.print(f"[bold]Result:[/] {passed}/{total} passed in {elapsed:.2f}s")

    if markdown is not None:
        markdown.parent.mkdir(parents=True, exist_ok=True)
        icon = "✅" if not failures else "❌"
        lines = [
            f"### Unit Tests: {icon} {passed}/{total} passed ({elapsed:.1f}s)",
            "",
        ]
        if failures:
            lines.append("**Failed suites:**")
            for tf, _ in failures:
                lines.append(f"- `{tf}`")
            lines.append("")
        markdown.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if failures:
        for tf, out in failures:
            console.print(f"\n[bold red]--- Failure output: {tf} ---[/]")
            console.print("\n".join(out.splitlines()[-30:]))
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
