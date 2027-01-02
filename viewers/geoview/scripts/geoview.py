#!/usr/bin/env python3
"""
geoview.py — CLI Typer + Rich for Lorenzetti GeoView (FastAPI + Three.js WebGL + Vector PDF).
"""

import sys
from pathlib import Path
from typing import Optional

# Avoid shadowing the `geoview` package with this script (`geoview.py`)
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
sys.path = [p for p in sys.path if p and str(Path(p).resolve()) != _SCRIPT_DIR]

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Lorenzetti GeoView — Detector Visualizer & Vector Exporter",
)
console = Console()


@app.command()
def main(
    input_file: Optional[Path] = typer.Option(None, "-i", "--input", help="Geometry JSON file (optional in Web UI mode)"),
    event_file: Optional[Path] = typer.Option(None, "-e", "--event", help="Optional HIT/ESD ROOT file"),
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host"),
    port: int = typer.Option(8050, "--port", help="HTTP server port"),
    dev_theme: bool = typer.Option(False, "--dev-theme", help="Enable Theme Studio tab for live color customization"),
    theme: Optional[Path] = typer.Option(None, "--theme", help="Path to exported theme JSON file"),
    debug: bool = typer.Option(False, "--debug", help="Enable verbose server logs"),
) -> None:
    from geoview import launch_visualizer

    console.print(
        Panel.fit(
            f"[bold cyan]GeoView UI:[/] http://{host}:{port}\n"
            f"[bold cyan]API Docs:[/]   http://{host}:{port}/docs\n"
            f"[bold]Geometry:[/]   {input_file or 'None (select via Directory in UI)'}\n"
            f"[bold]Event:[/]      {event_file or 'None'}",
            title="Lorenzetti GeoView (Three.js + FastAPI)",
        )
    )
    launch_visualizer(
        geometry_path=str(input_file) if input_file else None,
        event_file=str(event_file) if event_file else None,
        host=host,
        port=port,
        debug=debug,
        dev_theme=dev_theme,
        theme_path=str(theme) if theme else None,
    )


if __name__ == "__main__":
    app()
