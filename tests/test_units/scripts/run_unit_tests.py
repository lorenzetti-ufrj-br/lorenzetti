#!/usr/bin/env python3
"""Typer CLI runner for Lorenzetti unit tests across all packages."""

from typing import Optional

import typer
from typing_extensions import Annotated

from test_units import discover_and_run

app = typer.Typer(
    name="run_unit_tests",
    help="Discover and run Lorenzetti unit tests across all packages.",
    add_completion=False,
)


@app.command()
def main(
    package: Annotated[
        Optional[str],
        typer.Option("--package", "-p", help="Optional substring filter to run tests for matching packages only."),
    ] = None,
    verbosity: Annotated[
        int,
        typer.Option("--verbosity", "-v", help="Unittest verbosity level (0, 1, or 2)."),
    ] = 2,
) -> None:
    """Executes unit tests and exits with POSIX status code."""
    code = discover_and_run(package_filter=package, verbosity=verbosity)
    raise typer.Exit(code=code)


if __name__ == "__main__":
    app()
