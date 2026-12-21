"""NTUPLE and Parquet persistence stages and validation."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_ntuple_parquet


@stage("ntuple", deps=("verify_aod",), desc="Export AOD to ROOT NTUPLE")
def stage_ntuple(ctx: RunContext) -> None:
    run_cmd(
        [
            "ntuple_trf.py",
            "-i", str(ctx.path("Zee.AOD.root")),
            "-o", str(ctx.path("Zee.NTUPLE.root")),
        ],
        ctx,
        "ntuple",
    )


@stage("parquet", deps=("verify_aod",), desc="Export AOD to Apache Parquet")
def stage_parquet(ctx: RunContext) -> None:
    run_cmd(
        [
            "parquet_trf.py",
            "-i", str(ctx.path("Zee.AOD.root")),
            "-o", str(ctx.path("Zee.parquet")),
        ],
        ctx,
        "parquet",
    )


@stage("verify_ntuple_parquet", deps=("ntuple", "parquet"), desc="Validate NTUPLE and Parquet outputs")
def stage_verify_ntuple_parquet(ctx: RunContext) -> None:
    verify_ntuple_parquet(ctx.path("Zee.NTUPLE.root"), ctx.path("Zee.parquet"))
