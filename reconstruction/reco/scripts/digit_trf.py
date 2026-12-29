#!/usr/bin/env python3
from __future__ import annotations
"""
Script: digit_trf.py
Purpose: Performs the digitization step in the simulation chain.
         Converts Geant4 energy hits into digital signals (cells) by simulating
         electronic logical pulses, noise, and cross-talk.
Usage:
    digit_trf.py -i input.HIT.root -o output.ESD.root [options]
"""

from pathlib import Path
from typing_extensions import Annotated
import typer

from GaugiKernel import file_parallel_job, ComponentAccumulator, LoggingLevel, run_hook
from CaloCellBuilder import CaloCellBuilder
from RootStreamBuilder import (
    RootStreamHITReader,
    recordable,
    clear_recorded_items,
    RootStreamESDMaker,
    RootStreamESDFlags,
)


@file_parallel_job(ntuple_name="CollectionTree", output_replace=(".HIT", ".ESD"))
def main(
    input_file: Annotated[str | Path, typer.Option("-i", "--input-file", help="Path to input HIT file or directory")],
    output_file: Annotated[str | Path, typer.Option("-o", "--output-file", help="Path to output ESD file or directory")],
    number_of_threads: Annotated[int, typer.Option("-nt", "--number-of-threads", help="Threads allocated per worker")] = 1,
    nov: Annotated[int, typer.Option("--nov", "--number-of-events", help="Number of events to process.")] = -1,
    output_level: Annotated[str, typer.Option("-l", "--output-level", help="Logging verbosity level.")] = "INFO",
    save_all_cells: Annotated[bool, typer.Option("--save-all-cells", help="Save all cells in the ESD.")] = False,
    pre_init: Annotated[str, typer.Option("--pre-init", help="Pre-initialization Python code or .py script path.")] = "",
    pre_exec: Annotated[str, typer.Option("--pre-exec", help="Pre-execution Python code or .py script path.")] = "",
    post_exec: Annotated[str, typer.Option("--post-exec", help="Post-execution Python code or .py script path.")] = "",
):
    clear_recorded_items()

    input_file = str(input_file)
    output_file = str(output_file)
    outputLevel = LoggingLevel.toC(output_level)

    if save_all_cells:
        RootStreamESDFlags.SaveAllCells = True
        RootStreamESDFlags.OnlyRoI = False

    run_hook(pre_init, locals())

    HIT = RootStreamHITReader(
        "HITReader",
        InputFile=input_file,
        OutputHitsKey=recordable("Hits"),
        OutputEventKey=recordable("Events"),
        OutputTruthKey=recordable("Particles"),
        OutputSeedsKey=recordable("Seeds"),
        OutputLevel=outputLevel,
    )

    acc = ComponentAccumulator("ComponentAccumulator", output_file, HIT)

    calorimeter = CaloCellBuilder(
        "CaloCellBuilder",
        HistogramPath="Expert/Cells",
        OutputLevel=outputLevel,
        InputHitsKey=recordable("Hits"),
        InputSeedsKey=recordable("Seeds"),
        OnlyRoI=RootStreamESDFlags.OnlyRoI,
        OutputCellsKey=recordable("Cells"),
        OutputTruthCellsKey=recordable("TruthCells"),
        InputEventKey=recordable("Events"),
    )
    calorimeter.merge(acc)

    ESD = RootStreamESDMaker(
        "RootStreamESDMaker",
        OutputLevel=outputLevel,
    )
    acc += ESD

    run_hook(pre_exec, locals())
    acc.run(nov)
    run_hook(post_exec, locals())


if __name__ == "__main__":
    main()
