#!/usr/bin/env python3
from __future__ import annotations
"""
Script: simu_trf.py
Purpose: Simulates detector showers from generated events using Geant4.
Usage:
    simu_trf.py -i input.EVT.root -o output.HIT.root [options]
"""

from pathlib import Path
from typing_extensions import Annotated
import typer

from GaugiKernel import file_parallel_job, LoggingLevel, run_hook
from GaugiKernel.constants import MINUTES
from G4Kernel import EventReader, ComponentAccumulator, G4Flags
from RootStreamBuilder import recordable, clear_recorded_items, RootStreamHITMaker
from CaloHitBuilder import CaloHitBuilder, CaloHitFlags, FreeRunningFlags
from GeoKernel import DetectorConstructionCfg, DetectorType
from magfield import MagFieldFlags, MagFieldMode


@file_parallel_job(ntuple_name="CollectionTree", output_replace=(".EVT.", ".HIT."))
def main(
    input_file: Annotated[str | Path, typer.Option("-i", "--input-file", help="Input EVT file or directory")],
    output_file: Annotated[str | Path, typer.Option("-o", "--output-file", help="Destination HIT file or directory")],
    number_of_threads: Annotated[int, typer.Option("-nt", "--number-of-threads", help="Threads allocated per worker")] = 1,
    number_of_events: Annotated[int, typer.Option("--nov", "--number-of-events", help="The total number of events to run.")] = -1,
    output_level: Annotated[str, typer.Option("-l", "--output-level", help="The output level messenger.")] = "INFO",
    detector: Annotated[DetectorType, typer.Option("--detector", case_sensitive=False, help="Detector geometry model.")] = DetectorType.GALTIC,
    version: Annotated[int, typer.Option("--version", help="Detector geometry version (1 or 2).")] = 1,
    enable_magnetic_field: Annotated[bool, typer.Option("--enable-magnetic-field/--disable-magnetic-field", help="Enable or disable the magnetic field (enabled by default).")] = True,
    free_running_hits: Annotated[bool, typer.Option("--free-running-hits", help="Write hits in ATLAS HITS ntuple layout.")] = False,
    save_all_hits: Annotated[bool, typer.Option("--save-all-hits", help="Save all hits into the output file.")] = False,
    timeout: Annotated[int, typer.Option("--timeout", help="Timeout in minutes.")] = 10,
    pre_init: Annotated[str, typer.Option("--pre-init", help="Pre-initialization Python code or .py script path.")] = "",
    pre_exec: Annotated[str, typer.Option("--pre-exec", help="Pre-execution Python code or .py script path.")] = "",
    post_exec: Annotated[str, typer.Option("--post-exec", help="Post-execution Python code or .py script path.")] = "",
):
    clear_recorded_items()

    input_file = str(input_file)
    output_file = str(output_file)
    outputLevel = LoggingLevel.toC(output_level)

    # 1. Aplica flags de atalho passadas via CLI
    MagFieldFlags.Enable = bool(enable_magnetic_field)
    if free_running_hits:
        FreeRunningFlags.Enable = True
    if save_all_hits:
        CaloHitFlags.SaveAllHits = True

    # 2. Executa pre_init (customizações do usuário via Python ou script .py)
    run_hook(pre_init, locals())

    # 3. Resolve defaults e validações dos domínios
    MagFieldFlags.apply_defaults(Detector=detector)
    G4Flags.apply_defaults(Detector=detector)
    CaloHitFlags.apply_defaults(Detector=detector)
    FreeRunningFlags.apply_defaults(Detector=detector)

    # 4. Instancia a geometria via Factory Cfg
    det = DetectorConstructionCfg(detector.value, Detector=detector, Version=version)

    gun = EventReader(
        "EventReader",
        input_file,
        OutputEventKey=recordable("Events"),
        OutputTruthKey=recordable("Particles"),
        OutputSeedKey=recordable("Seeds"),
    )

    acc = ComponentAccumulator(
        "ComponentAccumulator",
        det,
        gun,
        NumberOfThreads=number_of_threads,
        OutputFile=output_file,
        Timeout=timeout * MINUTES,
    )

    calorimeter = CaloHitBuilder(
        "CaloHitBuilder",
        HistogramPath="Expert/Hits",
        OutputLevel=outputLevel,
        OutputHitsKey=recordable("Hits"),
        OnlyRoI=not CaloHitFlags.SaveAllHits,
        InputEventKey=recordable("Events"),
    )
    calorimeter.merge(acc)

    if FreeRunningFlags.writes_standard_hits():
        acc += RootStreamHITMaker("RootStreamHITMaker", OutputLevel=outputLevel)

    run_hook(pre_exec, locals())
    acc.run(number_of_events)
    run_hook(post_exec, locals())


if __name__ == "__main__":
    main()
