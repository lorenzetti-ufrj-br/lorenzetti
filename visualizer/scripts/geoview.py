#!/usr/bin/env python3
"""
geoview.py — CLI Typer + Rich for Lorenzetti GeoView (Dash 3 + FastAPI + Vector PDF).
"""

from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(add_completion=False, help="Lorenzetti GeoView — Detector Visualizer & Vector Exporter")
console = Console()


@app.command()
def main(
    input_file: Path = typer.Option(..., "-i", "--input", exists=True, help="Geometry JSON file"),
    event_file: Optional[Path] = typer.Option(None, "-e", "--event", help="Optional HIT/ESD ROOT file"),
    export_pdf: Optional[Path] = typer.Option(None, "--export-pdf", help="Headless vector export path (.pdf/.svg/.png)"),
    view: str = typer.Option("rz", "--view", help="Export view: rz, xy, 3d, report"),
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host"),
    port: int = typer.Option(8050, "--port", help="Dashboard port"),
    api_port: int = typer.Option(8051, "--api-port", help="FastAPI backend port"),
    debug: bool = typer.Option(False, "--debug", help="Enable Dash debug mode"),
) -> None:
    from visualizer import export_vector_pdf, launch_visualizer

    if export_pdf is not None:
        fmt = export_pdf.suffix.lstrip(".").lower() or "pdf"
        out = export_vector_pdf(str(input_file), str(export_pdf), view=view, fmt=fmt)
        console.print(Panel.fit(f"[bold green]Exportado:[/] {out}", title="Lorenzetti GeoView"))
        return

    console.print(
        Panel.fit(
            f"[bold cyan]Dashboard:[/] http://{host}:{port}\n"
            f"[bold cyan]API:[/]       http://{host}:{api_port}/docs\n"
            f"[bold]Geometry:[/]  {input_file}\n"
            f"[bold]Event:[/]     {event_file or 'None'}",
            title="Lorenzetti GeoView (Dash 3)",
        )
    )
    launch_visualizer(
        geometry_path=str(input_file),
        event_file=str(event_file) if event_file else None,
        host=host,
        port=port,
        api_port=api_port,
        debug=debug,
    )


if __name__ == "__main__":
    app()
