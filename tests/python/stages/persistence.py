"""NTUPLE and Parquet persistence stages and output validation."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import run_object_counts, verify_ntuple_parquet


@stage("ntuple", deps=("verify_aod",), desc="Export AOD to ROOT NTUPLE")
def stage_ntuple(ctx: RunContext) -> None:
    """Flatten ``<Sample>_AOD`` into an analysis-ready ROOT NTUPLE in parallel.

    Dependencies: ``verify_aod``.
    Input: ``<out_dir>/<Sample>_AOD``.
    Output: ``<out_dir>/<Sample>.NTUPLE.root``.
    """
    run_cmd(
        [
            "ntuple_trf.py",
            "-i", str(ctx.sample_dir("AOD")),
            "-o", str(ctx.sample_file("NTUPLE")),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "ntuple",
    )


@stage("parquet", deps=("verify_aod",), desc="Export AOD to Apache Parquet")
def stage_parquet(ctx: RunContext) -> None:
    """Export ``<Sample>_AOD`` to columnar Apache Parquet in parallel.

    Dependencies: ``verify_aod``.
    Input: ``<out_dir>/<Sample>_AOD``.
    Output: ``<out_dir>/<Sample>.parquet``.
    """
    run_cmd(
        [
            "parquet_trf.py",
            "-i", str(ctx.sample_dir("AOD")),
            "-o", str(ctx.path(f"{ctx.sample_prefix}.parquet")),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "parquet",
    )


@stage("verify_ntuple_parquet", deps=("ntuple", "parquet"), desc="Validate NTUPLE and Parquet outputs")
def stage_verify_ntuple_parquet(ctx: RunContext) -> None:
    """Verify that both ``<Sample>.NTUPLE.root`` and ``<Sample>.parquet`` are non-empty and readable.

    Dependencies: ``ntuple``, ``parquet``.
    """
    verify_ntuple_parquet(ctx.sample_file("NTUPLE"), ctx.path(f"{ctx.sample_prefix}.parquet"))


@stage("count_objects", deps=("verify_aod",), desc="Audit all EDM containers, object counts & links")
def stage_count_objects(ctx: RunContext) -> None:
    """Inspect AOD (and merged HIT/ESD if present) and print container/object/link count tables.

    Dependencies: ``verify_aod``.
    Output: ``<out_dir>/object_counts.md``.
    """
    files = [f for f in (ctx.sample_file("HIT"), ctx.sample_file("ESD"), ctx.sample_file("AOD")) if f.is_file()]
    if not files:
        files = [ctx.sample_file("AOD")]
    run_object_counts(
        files=files,
        md_path=ctx.path("object_counts.md"),
    )
