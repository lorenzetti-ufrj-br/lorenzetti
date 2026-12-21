"""Digitization and ESD EDM link validation stages."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_esd_links


@stage("digitization", deps=("verify_hit",), desc="Digitize HIT to ESD (auto-detecting detector via Metadata)")
def stage_digitization(ctx: RunContext) -> None:
    run_cmd(
        [
            "digit_trf.py",
            "-i", str(ctx.path("Zee.HIT.root")),
            "-o", str(ctx.path("Zee.ESD.root")),
        ],
        ctx,
        "digitization",
    )


@stage("verify_esd", deps=("digitization",), desc="Validate Zee.ESD.root Metadata & CaloCell<->Descriptor links")
def stage_verify_esd(ctx: RunContext) -> None:
    verify_esd_links(ctx.path("Zee.ESD.root"), expected_nov=ctx.nov, detector=ctx.detector)
