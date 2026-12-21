"""Geant4 simulation, pileup merge, and HIT validation stages."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_hit_file, verify_merge_file


@stage("simulation", deps=("verify_evt_zee",), desc="Simulate Zee HIT with Geant4")
def stage_simulation(ctx: RunContext) -> None:
    run_cmd(
        [
            "simu_trf.py",
            "-i", str(ctx.path("Zee.EVT.root")),
            "-o", str(ctx.path("Zee.HIT.root")),
            "--detector", ctx.detector,
            "--version", str(ctx.version),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "simulation",
    )


@stage("verify_hit", deps=("simulation",), desc="Validate Zee.HIT.root Metadata & CaloHits")
def stage_verify_hit(ctx: RunContext) -> None:
    verify_hit_file(ctx.path("Zee.HIT.root"), expected_nov=ctx.nov, detector=ctx.detector)


@stage("merge", deps=("simulation", "verify_evt_minbias"), desc="Simulate MinBias and merge pileup HITs")
def stage_merge(ctx: RunContext) -> None:
    run_cmd(
        [
            "simu_trf.py",
            "-i", str(ctx.path("mb.EVT.root")),
            "-o", str(ctx.path("mb.HIT.root")),
            "--detector", ctx.detector,
            "--version", str(ctx.version),
            "-nt", "1",
            "--merge",
        ],
        ctx,
        "merge_simu_mb",
    )
    run_cmd(
        [
            "merge_trf.py",
            "-i", str(ctx.path("Zee.HIT.root")),
            "--pileup-files", str(ctx.path("mb.HIT.root")),
            "--pileup-avg", "2",
            "--pileup-sigma", "0",
            "-o", str(ctx.path("Zee.merged.HIT.root")),
        ],
        ctx,
        "merge",
    )


@stage("verify_merge", deps=("merge",), desc="Validate Zee.merged.HIT.root Metadata & energy")
def stage_verify_merge(ctx: RunContext) -> None:
    verify_merge_file(
        merged_path=ctx.path("Zee.merged.HIT.root"),
        signal_path=ctx.path("Zee.HIT.root"),
        expected_nov=ctx.nov,
        detector=ctx.detector,
    )
