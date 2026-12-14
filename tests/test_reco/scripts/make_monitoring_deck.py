#!/usr/bin/env python3
"""Standalone Typer CLI to generate monitoring PDF figures and 16:9 PDF slide deck."""

from pathlib import Path
from typing import Optional

import typer
from typing_extensions import Annotated

from test_reco.report import generate_monitoring_report

app = typer.Typer(
    name="make_monitoring_deck",
    help="Generate individual PDF figures and a 16:9 PDF slide deck from a monitoring ROOT file.",
    add_completion=False,
)


@app.command()
def main(
    input_file: Annotated[Path, typer.Option("-i", "--input-file", help="Input monitoring ROOT file.")],
    deck: Annotated[Optional[Path], typer.Option("--deck", help="Output 16:9 PDF slide deck path.")] = Path(
        "monitoring_deck.pdf"
    ),
    figures_dir: Annotated[
        Optional[Path],
        typer.Option("--figures-dir", help="Directory for individual histogram PDFs."),
    ] = None,
    reference: Annotated[
        Optional[Path],
        typer.Option("-r", "--reference", help="Optional reference monitoring ROOT file for comparison."),
    ] = None,
    detector: Annotated[str, typer.Option("--detector", help="Detector label for the cover slide.")] = "GALTIC (version 2)",
) -> None:
    """Generates PDF figures and/or a 16:9 PDF slide deck from expert_monitoring.root."""
    count, out_deck = generate_monitoring_report(
        input_file=input_file,
        deck_pdf=deck,
        figures_dir=figures_dir,
        reference_file=reference,
        detector=detector,
    )
    typer.echo(f"Processed {count} histograms. Deck: {out_deck}")


if __name__ == "__main__":
    app()
