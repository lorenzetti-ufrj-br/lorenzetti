#!/usr/bin/env python3
"""
prodview.py — Standalone launcher for Lorenzetti ProdView (BigPanDA-lite Web Monitor).
"""

import sys
from pathlib import Path
from typing import Optional

# Avoid shadowing the `prodview` package with this script (`prodview.py`)
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
sys.path = [p for p in sys.path if p and str(Path(p).resolve()) != _SCRIPT_DIR]

import typer

app = typer.Typer(
    add_completion=False,
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Launch Lorenzetti ProdView (BigPanDA-lite SLURM Production Monitor).",
)


@app.command()
def main(
    target_dir: Optional[Path] = typer.Argument(
        None,
        help="Optional campaign directory or root folder containing multiple campaigns.",
    ),
    host: str = typer.Option("127.0.0.1", "--host", help="Bind host address"),
    port: int = typer.Option(8050, "--port", "-p", help="Bind HTTP port"),
    dev_theme: bool = typer.Option(False, "--dev-theme", help="Enable Theme Studio sidebar"),
    theme: Optional[Path] = typer.Option(None, "--theme", help="Path to custom theme JSON file"),
) -> None:
    """Start the ProdView web server."""
    from prodview import launch_monitor

    launch_monitor(
        root_dir=target_dir,
        host=host,
        port=port,
        dev_theme=dev_theme,
        theme_path=theme,
    )


if __name__ == "__main__":
    app()
