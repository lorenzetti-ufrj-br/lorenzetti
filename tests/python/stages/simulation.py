"""Geant4 detector simulation, pileup superposition, and HIT validation stages."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_hit_file, verify_merge_file


@stage("simulation", deps=("verify_evt_zee",), desc="Simulate HIT with Geant4")
def stage_simulation(ctx: RunContext) -> None:
    """Run multi-threaded Geant4 simulation on ``<Sample>.EVT.root`` and merge worker outputs.

    Dependencies: ``verify_evt_zee``.
    Input: ``<out_dir>/<Sample>.EVT.root``.
    Output: ``<out_dir>/<Sample>.HIT.root`` (with ``Metadata/`` embedded).
    """
    run_cmd(
        [
            "simu_trf.py",
            "-i", str(ctx.sample_file("EVT")),
            "-o", str(ctx.sample_file("HIT")),
            "--detector", ctx.detector,
            "--version", str(ctx.version),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "simulation",
    )


@stage("verify_hit", deps=("simulation",), desc="Validate HIT Metadata & CaloHits")
def stage_verify_hit(ctx: RunContext) -> None:
    """Validate ``<Sample>.HIT.root`` Metadata (unique ``;1`` cycle, Detector, Flags) and CaloHits.

    Dependencies: ``simulation``.
    Objective: confirm hadd deduplication and finite calorimeter energy deposits.
    """
    verify_hit_file(ctx.sample_file("HIT"), expected_nov=ctx.nov, detector=ctx.detector)


@stage("merge", deps=("simulation", "verify_evt_minbias"), desc="Simulate MinBias and merge pileup HITs")
def stage_merge(ctx: RunContext) -> None:
    """Simulate MinBias EVT events and overlay them onto ``Zee.HIT.root`` via ``merge_trf.py``.

    Dependencies: ``simulation``, ``verify_evt_minbias``.
    Inputs: ``<out_dir>/Zee.HIT.root``, ``<out_dir>/mb.EVT.root``.
    Outputs: ``<out_dir>/mb.HIT.root``, ``<out_dir>/Zee.merged.HIT.root``.
    """
    # Step 1: simulate minimum-bias hits with the same detector geometry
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
    # Step 2: overlay MinBias pileup onto signal hits (mu = 2)
    run_cmd(
        [
            "merge_trf.py",
            "-i", str(ctx.path("Zee.HIT.root")),
            "--pileup-files", str(ctx.path("mb.HIT.root")),
            "--pileup-avg", "2",
            "--pileup-sigma", "0",
            "-nt", str(ctx.threads),
            "--merge",
            "-o", str(ctx.path("Zee.merged.HIT.root")),
        ],
        ctx,
        "merge",
    )


@stage("verify_merge", deps=("merge",), desc="Validate Zee.merged.HIT.root Metadata & energy")
def stage_verify_merge(ctx: RunContext) -> None:
    """Verify merged HIT Metadata integrity and confirm pileup adds non-negative energy.

    Dependencies: ``merge``.
    Objective: ensure ``E_total(merged) >= E_total(signal)`` and Metadata remains deduplicated.
    """
    verify_merge_file(
        merged_path=ctx.path("Zee.merged.HIT.root"),
        signal_path=ctx.path("Zee.HIT.root"),
        expected_nov=ctx.nov,
        detector=ctx.detector,
    )
