#!/usr/bin/env python3
"""Typer CLI runner for Lorenzetti end-to-end reconstruction sequence tests."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

import typer
from typing_extensions import Annotated

ORDERED_TEST_MODULES: List[str] = [
    "test_reco.test_generators",
    "test_reco.test_reco_sequence",
    "test_reco.test_pileup_merge_sequence",
    "test_reco.test_monitoring_sequence",
]

app = typer.Typer(
    name="run_reco_tests",
    help="Run Lorenzetti end-to-end reconstruction sequence tests with shared artifact reuse.",
    add_completion=False,
)


@app.command()
def main(
    detector: Annotated[
        str,
        typer.Option("--detector", "-d", help="Detector geometry model (e.g. galtic, atlas)."),
    ] = "galtic",
    version: Annotated[
        int,
        typer.Option("--version", "-v", help="Detector geometry version integer (1, 2, 3, ...)."),
    ] = 2,
    nov: Annotated[
        int,
        typer.Option("--nov", help="Number of events to generate and process."),
    ] = 5,
    output_dir: Annotated[
        Optional[Path],
        typer.Option("-o", "--output-dir", help="Optional directory to preserve ROOT/PDF test artifacts."),
    ] = None,
    stage: Annotated[
        Optional[str],
        typer.Option("--stage", "-s", help="Optional single stage: generators, reco, pileup, or monitoring."),
    ] = None,
) -> None:
    """Configures a shared session directory and executes tests/test_reco/python/ in dependency order."""
    if version < 1:
        raise typer.BadParameter(f"--version must be >= 1, got {version}.")
    if nov < 1:
        raise typer.BadParameter(f"--nov must be >= 1, got {nov}.")

    os.environ["LORENZETTI_TEST_DETECTOR"] = detector.strip().lower()
    os.environ["LORENZETTI_TEST_VERSION"] = str(version)
    os.environ["LORENZETTI_TEST_NOV"] = str(nov)

    tmp_session: Optional[tempfile.TemporaryDirectory] = None
    if output_dir is not None:
        session_path = output_dir.resolve()
        session_path.mkdir(parents=True, exist_ok=True)
    elif os.environ.get("LORENZETTI_TEST_OUTPUT_DIR"):
        session_path = Path(os.environ["LORENZETTI_TEST_OUTPUT_DIR"]).resolve()
        session_path.mkdir(parents=True, exist_ok=True)
    else:
        tmp_session = tempfile.TemporaryDirectory(prefix=f"lzt_reco_{detector}_{version}_")
        session_path = Path(tmp_session.name)

    os.environ["LORENZETTI_TEST_SESSION_DIR"] = str(session_path)

    stage_map = {
        "generators": ["test_reco.test_generators"],
        "reco": ["test_reco.test_reco_sequence"],
        "pileup": ["test_reco.test_pileup_merge_sequence"],
        "monitoring": ["test_reco.test_monitoring_sequence"],
    }
    if stage is not None:
        key = stage.strip().lower()
        if key not in stage_map:
            raise typer.BadParameter(f"Unknown --stage '{stage}'. Choose from: {', '.join(stage_map)}.")
        modules = stage_map[key]
    else:
        modules = ORDERED_TEST_MODULES

    typer.echo(
        f"=== Running Lorenzetti Reco Tests "
        f"(detector={detector}, version={version}, nov={nov}, session={session_path}) ==="
    )

    try:
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        for mod_name in modules:
            suite.addTests(loader.loadTestsFromName(mod_name))

        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        exit_code = 0 if result.wasSuccessful() else 1
    finally:
        if tmp_session is not None:
            tmp_session.cleanup()

    raise typer.Exit(code=exit_code)


if __name__ == "__main__":
    app()
