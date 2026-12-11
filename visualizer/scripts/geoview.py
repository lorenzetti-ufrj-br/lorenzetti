#!/usr/bin/env python3
"""
geoview.py - Command-line interface for the Lorenzetti GeoView Visualizer.

Usage:
    geoview.py -i build/data/GALTIC/galtic_v1_geometry.json -p 8080
    geoview.py -i build/data/ATLAS/atlas_geometry.json --export-pdf atlas_rz.pdf --view rz
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional
from typing_extensions import Annotated
import typer
from rich.console import Console
from rich.table import Table
from rich import box

from visualizer import (
    Camera3DConfig,
    DrawingConfig,
    export_vector_pdf,
    launch_visualizer,
    load_geometry,
)

app = typer.Typer(help="Lorenzetti GeoView: Interactive 3D/2D Detector Visualizer & Vector PDF Exporter.")
console = Console()


@app.command()
def main(
    input_file: Annotated[Path, typer.Option("-i", "--input", help="Path to canonical geometry JSON file.")],
    event_file: Annotated[Optional[Path], typer.Option("-e", "--event-file", help="Optional HIT or ESD ROOT file for Event Display.")] = None,
    event_idx: Annotated[int, typer.Option("--event", help="Event index to display/export (default: 0).")] = 0,
    min_energy: Annotated[float, typer.Option("--min-energy", help="Minimum cell energy in MeV (default: 50.0).")] = 50.0,
    port: Annotated[int, typer.Option("-p", "--port", help="HTTP port for interactive server.")] = 8080,
    host: Annotated[str, typer.Option("--host", help="Bind host address.")] = "127.0.0.1",
    no_browser: Annotated[bool, typer.Option("--no-browser", help="Do not open browser automatically.")] = False,
    export_pdf: Annotated[Optional[Path], typer.Option("--export-pdf", help="Export vector PDF/SVG/PNG and exit.")] = None,
    view: Annotated[str, typer.Option("--view", help="View mode for direct export: 'rz', 'xy', or '3d'.")] = "rz",
    z_slice: Annotated[float, typer.Option("--z-slice", help="Z slice in mm for 'xy' view.")] = 0.0,
    layout: Annotated[Optional[Path], typer.Option("--layout", help="Optional DrawingConfig JSON layout file.")] = None,
) -> None:
    if not input_file.is_file():
        console.print(f"[bold red]Error:[/bold red] Geometry file not found: {input_file}")
        raise typer.Exit(code=1)

    geom = load_geometry(str(input_file))
    meta = geom.get("metadata", {})
    groups = geom.get("groups", {})

    table = Table(title="Lorenzetti GeoView", box=box.ROUNDED, border_style="cyan")
    table.add_column("Property", style="bold white")
    table.add_column("Value", style="cyan")
    table.add_row("Geometry File", str(input_file))
    table.add_row("Detector", f"{meta.get('detector', 'Unknown')} (v{meta.get('version', '?')})")
    table.add_row("Total Volumes", str(len(geom.get("volumes", []))))
    table.add_row("Subsystem Groups", ", ".join(f"{k}({len(v)})" for k, v in groups.items()))
    if event_file is not None:
        table.add_row("Event ROOT File", f"{event_file} (event={event_idx}, E>{min_energy} MeV)")
    console.print(table)

    if export_pdf is not None:
        cfg: Optional[DrawingConfig] = None
        if layout is not None:
            if not layout.is_file():
                console.print(f"[bold red]Error:[/bold red] Layout file not found: {layout}")
                raise typer.Exit(code=1)
            with open(layout, "r", encoding="utf-8") as f:
                cfg = DrawingConfig.model_validate(json.load(f))
        else:
            ext = export_pdf.suffix.lstrip(".").lower()
            fmt = ext if ext in ("pdf", "svg", "png") else "pdf"
            if view == "3d":
                cfg = DrawingConfig(view="3d", camera_3d=Camera3DConfig(), output_format=fmt)
            else:
                from visualizer.viewer.scene_2d import build_default_2d_config

                cfg = build_default_2d_config(geom, view="xy" if view == "xy" else "rz", z_slice_mm=z_slice)
                cfg.output_format = fmt
            if event_file is not None:
                cfg.event_index = event_idx
                cfg.min_energy_mev = min_energy
                cfg.show_cells = True

        event_data = None
        if event_file is not None:
            from visualizer.core.event_loader import EventLoader

            event_data = EventLoader(str(event_file)).get_event(idx=event_idx, min_energy_mev=min_energy)

        export_vector_pdf(str(input_file), str(export_pdf), view=view, config=cfg, event_data=event_data)
        console.print(f"[bold green]Exported vector drawing ({cfg.view}, {cfg.output_format}) to:[/bold green] {export_pdf}")
        return

    console.print(f"[bold green]Starting GeoView server at[/bold green] http://{host}:{port}")
    launch_visualizer(
        str(input_file),
        port=port,
        host=host,
        open_browser=not no_browser,
        event_file=str(event_file) if event_file is not None else None,
    )


if __name__ == "__main__":
    app()
