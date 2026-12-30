#!/usr/bin/env python3
"""
geoview.py — CLI Typer + Rich for Lorenzetti GeoView (FastAPI + Three.js WebGL + Vector PDF).
"""

from pathlib import Path
from typing import Optional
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
    export_pdf: Optional[Path] = typer.Option(None, "--export-pdf", help="Headless vector export path (.pdf/.svg/.png)"),
    view: str = typer.Option("rz", "--view", help="Export view: rz, xy, 3d, report"),
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host"),
    port: int = typer.Option(8050, "--port", help="HTTP server port"),
    dev_theme: bool = typer.Option(False, "--dev-theme", help="Enable Theme Studio tab for live color customization"),
    theme: Optional[Path] = typer.Option(None, "--theme", help="Path to exported theme JSON file"),
    debug: bool = typer.Option(False, "--debug", help="Enable verbose server logs"),
) -> None:
    from visualizer import export_vector_pdf, launch_visualizer

    if export_pdf is not None:
        if input_file is None or not input_file.is_file():
            console.print("[red]Error:[/red] --input (-i) is required for headless --export-pdf.")
            raise typer.Exit(code=1)
        fmt = export_pdf.suffix.lstrip(".").lower() or "pdf"
        out = export_vector_pdf(str(input_file), str(export_pdf), view=view, fmt=fmt)
        console.print(Panel.fit(f"[bold green]Exported:[/] {out}", title="Lorenzetti GeoView"))
        return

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
