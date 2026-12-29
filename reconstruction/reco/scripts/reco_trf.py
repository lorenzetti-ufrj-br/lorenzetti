#!/usr/bin/env python3

from pathlib import Path
from typing_extensions import Annotated
import typer

from GaugiKernel import file_parallel_job, ComponentAccumulator, LoggingLevel, run_hook
from RootStreamBuilder import RootStreamESDReader, recordable, clear_recorded_items, RootStreamAODMaker
from CaloCellBuilder import CaloCellNoiseSuppression
from CaloClusterBuilder import CaloClusterMaker
from CaloRingsBuilder import CaloRingsBuilderCfg
from EgammaBuilder import ElectronBuilderCfg


@file_parallel_job(ntuple_name="CollectionTree", output_replace=(".ESD", ".AOD"))
def main(
    input_file: Annotated[str | Path, typer.Option("-i", "--input-file", help="Path to input ESD file or directory")],
    output_file: Annotated[str | Path, typer.Option("-o", "--output-file", help="Path to output AOD file or directory")],
    number_of_threads: Annotated[int, typer.Option("-nt", "--number-of-threads", help="Threads allocated per worker")] = 1,
    nov: Annotated[int, typer.Option("--nov", "--number-of-events", help="The total number of events to run.")] = -1,
    output_level: Annotated[str, typer.Option("-l", "--output-level", help="Logging verbosity.")] = "INFO",
    filter_by_sigma: Annotated[bool, typer.Option("--filter-by-sigma/--no-filter-by-sigma", help="Filter cells by noise sigma threshold.")] = False,
    sigma_threshold: Annotated[float, typer.Option("--sigma-threshold", help="Noise sigma threshold for cell filtering (E > threshold * sigma).")] = 2.0,
    enable_monitoring: Annotated[bool, typer.Option("--enable-monitoring/--no-monitoring", help="Include EgammaMonitoring TH1 histograms in output (enabled by default).")] = True,
    monitoring_file: Annotated[str, typer.Option("--monitoring-file", help="Destination file for expert monitoring ROOT histograms.")] = "expert_monitoring.root",
    pre_init: Annotated[str, typer.Option("--pre-init", "-p", "--preexec", help="Pre-initialization Python code or .py script path.")] = "",
    pre_exec: Annotated[str, typer.Option("--pre-exec", help="Pre-execution Python code or .py script path.")] = "",
    post_exec: Annotated[str, typer.Option("--post-exec", help="Post-execution Python code or .py script path.")] = "",
):
    """
    Executes the offline reconstruction chain.
    Reads digitized cells (ESD), builds calorimeter clusters, computes
    ring variables (Rings), and reconstructs electron candidates.
    """
    clear_recorded_items()

    input_file = str(input_file)
    output_file = str(output_file)
    outputLevel = LoggingLevel.toC(output_level)

    run_hook(pre_init, locals())


    ESD = RootStreamESDReader(
        "ESDReader",
        InputFile=input_file,
        OutputCellsKey="Cells_original" if filter_by_sigma else recordable("Cells"),
        OutputCellsTruthKey=recordable("TruthCells"),
        OutputEventKey=recordable("Events"),
        OutputTruthKey=recordable("Particles"),
        OutputSeedsKey=recordable("Seeds"),
        OutputLevel=outputLevel,
    )

    acc = ComponentAccumulator("ComponentAccumulator", output_file, ESD)

    if filter_by_sigma:
        acc += CaloCellNoiseSuppression(
            "CaloCellNoiseSuppression",
            InputCellsKey="Cells_original",
            OutputCellsKey=recordable("Cells"),
            SigmaThreshold=sigma_threshold,
            OutputLevel=outputLevel,
        )

    cluster = CaloClusterMaker(
        "CaloClusterMaker",
        InputCellsKey=recordable("Cells"),
        InputSeedsKey=recordable("Seeds"),
        OutputClusterKey=recordable("Clusters"),
        HistogramPath="Expert/Clusters",
        OutputLevel=outputLevel,
    )

    hypo = ElectronBuilderCfg(
        "ElectronBuilder",
        InputClusterKey=recordable("Clusters"),
        OutputElectronKey=recordable("Electrons"),
        OutputLevel=outputLevel,
    )

    acc_rings = CaloRingsBuilderCfg(
        "CaloRingsBuilder",
        InputClusterKey=recordable("Clusters"),
        OutputRingerKey=recordable("Rings"),
        HistogramPath="Expert/Rings",
        OutputLevel=outputLevel,
    )

    AOD = RootStreamAODMaker(
        "RootStreamAODMaker",
        OutputLevel=outputLevel,
    )

    acc += cluster
    acc += acc_rings
    acc += hypo
    acc += AOD

    if enable_monitoring:
        from EgammaMonitoring import EgammaMonitoringMakerCfg
        mon = EgammaMonitoringMakerCfg(
            "EgammaMonitoringMaker",
            InputClusterKey=recordable("Clusters"),
            InputElectronKey=recordable("Electrons"),
            InputEventInfoKey=recordable("Events"),
            InputRingsKeys=[
                "Rings",
                "Rings_Asym",
                "Rings_Cross",
                "Rings_Corner",
                "Rings_Strips",
                "Rings_Custom",
            ],
            OutputLevel=outputLevel,
        )
        acc += mon

    print(acc)
    run_hook(pre_exec, locals())
    acc.run(nov)
    run_hook(post_exec, locals())


if __name__ == "__main__":
    main()
