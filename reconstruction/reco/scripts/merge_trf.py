#!/usr/bin/env python3

import os
import glob
from pathlib import Path
from typing import List
from typing_extensions import Annotated
import typer

from GaugiKernel import file_parallel_job, ComponentAccumulator, LoggingLevel, run_hook
from RootStreamBuilder import RootStreamHITReader, recordable, clear_recorded_items, RootStreamHITMaker
from CaloHitBuilder import CaloHitPileupMergeCfg


@file_parallel_job(ntuple_name="CollectionTree", output_replace=(".HIT.", ".HIT_Merged."))
def main(
    input_file: Annotated[str | Path, typer.Option("-i", "--input-file", help="Input signal HIT file or directory")],
    output_file: Annotated[str | Path, typer.Option("-o", "--output-file", help="Output merged HIT file or directory")],
    pileup_files: Annotated[str, typer.Option("--pileup-files", help="Path, glob pattern or directory of MinBias HIT files")] = "",
    pileup_avg: Annotated[float, typer.Option("--pileup-avg", help="Average pileup value (mu)")] = 0.0,
    pileup_sigma: Annotated[float, typer.Option("--pileup-sigma", help="Pileup sigma fluctuation")] = 0.0,
    number_of_threads: Annotated[int, typer.Option("-nt", "--number-of-threads", help="Threads allocated per worker")] = 1,
    nov: Annotated[int, typer.Option("--nov", "--number-of-events", help="The total number of events to run.")] = -1,
    output_level: Annotated[str, typer.Option("-l", "--output-level", help="Logging verbosity level.")] = "INFO",
    pre_init: Annotated[str, typer.Option("--pre-init", "-c", "--command", help="Pre-initialization Python code or .py script path.")] = "",
    pre_exec: Annotated[str, typer.Option("--pre-exec", help="Pre-execution Python code or .py script path.")] = "",
    post_exec: Annotated[str, typer.Option("--post-exec", help="Post-execution Python code or .py script path.")] = "",
):
    """
    Simulates pileup superposition by overlaying minimum bias events onto signal events.
    """
    clear_recorded_items()

    input_file = str(input_file)
    output_file = str(output_file)
    outputLevel = LoggingLevel.toC(output_level)

    run_hook(pre_init, locals())

    def resolve_files(p_str: str) -> List[str]:
        p = Path(p_str)
        if p.is_dir():
            return [str(f) for f in sorted(p.glob("*.root"))]
        if any(c in p_str for c in ["*", "?", "["]):
            return sorted(glob.glob(p_str))
        return [str(p)]

    if not pileup_files:
        raise ValueError("MinBias pileup files must be specified via --pileup-files")

    pu_list = resolve_files(pileup_files)

    reader = RootStreamHITReader(
        "HITReader",
        InputFile=input_file,
        OutputHitsKey="Hits_Signal",
        OutputEventKey="Events_Signal",
        OutputTruthKey=recordable("Particles"),
        OutputSeedsKey=recordable("Seeds"),
        OutputLevel=outputLevel,
    )

    acc = ComponentAccumulator("ComponentAccumulator", output_file, reader)

    pileup = CaloHitPileupMergeCfg(
        "CaloHitPileupMerge",
        PileupFiles=pu_list,
        PileupAvg=pileup_avg,
        PileupSigma=pileup_sigma,
        InputHitsKey="Hits_Signal",
        InputEventKey="Events_Signal",
        OutputHitsKey=recordable("Hits"),
        OutputEventKey=recordable("Events"),
        OutputLevel=outputLevel,
    )
    acc += pileup

    HIT = RootStreamHITMaker(
        "RootStreamHITMaker",
        ItemList=[
            "EventInfoContainer#Events",
            "CaloHitContainer#Hits",
            "TruthParticleContainer#Particles",
            "SeedContainer#Seeds",
        ],
        OutputLevel=outputLevel,
    )
    acc += HIT
    run_hook(pre_exec, locals())
    acc.run(nov)
    run_hook(post_exec, locals())


if __name__ == "__main__":
    main()
