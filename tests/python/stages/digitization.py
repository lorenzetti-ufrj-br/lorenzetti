"""Digitization and ESD EDM link validation stages."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_esd_links


@stage("digitization", deps=("verify_hit",), desc="Digitize HIT to ESD (auto-detecting detector via Metadata)")
def stage_digitization(ctx: RunContext) -> None:
    """Run ``digit_trf.py`` on ``Zee.HIT.root`` without passing ``--detector``.

    Dependencies: ``verify_hit``.
    Input: ``<out_dir>/Zee.HIT.root``.
    Output: ``<out_dir>/Zee.ESD.root``.
    Objective: exercise pulse shaping, optimal filtering, RoI filtering, and automatic
    detector resolution from ROOT ``Metadata/``.
    """
    run_cmd(
        [
            "digit_trf.py",
            "-i", str(ctx.path("Zee.HIT.root")),
            "-o", str(ctx.path("Zee.ESD.root")),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "digitization",
    )


@stage("verify_esd", deps=("digitization",), desc="Validate Zee.ESD.root Metadata & CaloCell<->Descriptor links")
def stage_verify_esd(ctx: RunContext) -> None:
    """Validate ``Zee.ESD.root`` Metadata propagation and 1-to-1 CaloCell <-> CaloDetDescriptor links.

    Dependencies: ``digitization``.
    Objective: guarantee zero broken descriptor links and finite cell energies.
    """
    verify_esd_links(ctx.path("Zee.ESD.root"), expected_nov=ctx.nov, detector=ctx.detector)
