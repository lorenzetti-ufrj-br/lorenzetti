#!/usr/bin/env python3

from pathlib import Path
from typing_extensions import Annotated
import typer

from GaugiKernel import file_parallel_job, ComponentAccumulator, LoggingLevel, run_hook
from RootStreamBuilder import RootStreamAODReader, recordable, RootStreamNtupleMaker


@file_parallel_job(ntuple_name="physics", output_replace=(".AOD", ".NTUPLE"))
def main(
    input_file: Annotated[str | Path, typer.Option("-i", "--input-file", help="The input file or folder to run the job.")],
    output_file: Annotated[str | Path, typer.Option("-o", "--output-file", help="The output file or folder.")],
    number_of_threads: Annotated[int, typer.Option("-nt", "--number-of-threads", help="Threads allocated per worker")] = 1,
    nov: Annotated[int, typer.Option("--nov", "--number-of-events", help="The total number of events to run.")] = -1,
    output_level: Annotated[str, typer.Option("-l", "--output-level", help="Logging verbosity.")] = "INFO",
    pre_init: Annotated[str, typer.Option("--pre-init", "-p", "--preexec", help="Pre-initialization Python code or .py script path.")] = "",
    pre_exec: Annotated[str, typer.Option("--pre-exec", help="Pre-execution Python code or .py script path.")] = "",
    post_exec: Annotated[str, typer.Option("--post-exec", help="Post-execution Python code or .py script path.")] = "",
    schema_file: Annotated[str, typer.Option("-s", "--schema", help="Path to JSON file with branch schema dictionary.")] = "",
):
    """
    Creates an analysis flat ntuple (TTree 'physics') from AOD input files.
    """
    input_file = str(input_file)
    output_file = str(output_file)
    outputLevel = LoggingLevel.toC(output_level)

    run_hook(pre_init, locals())

    schema_dict = {}
    if schema_file:
        import json
        with open(schema_file, "r") as f:
            schema_dict = json.load(f)

    AOD = RootStreamAODReader(
        "AODReader",
        InputFile=input_file,
        TreeName="CollectionTree",
        OutputLevel=outputLevel,
    )

    acc = ComponentAccumulator("ComponentAccumulator", output_file, AOD)

    ntuple = RootStreamNtupleMaker(
        "NtupleMaker",
        OutputLevel=outputLevel,
        InputEventKey=recordable("Events"),
        InputTruthKey=recordable("Particles"),
        InputSeedsKey=recordable("Seeds"),
        InputClusterKey=recordable("Clusters"),
        InputElectronKey=recordable("Electrons"),
        InputRingerKeys=[
            recordable("Rings"),
            recordable("Rings_Asym"),
            recordable("Rings_Cross"),
            recordable("Rings_Corner"),
            recordable("Rings_Strips"),
            recordable("Rings_Custom"),
        ],
        OutputNtupleName="physics",
        Schema=schema_dict,
    )
    acc += ntuple
    print(acc)
    run_hook(pre_exec, locals())
    acc.run(nov)
    run_hook(post_exec, locals())


if __name__ == "__main__":
    main()
