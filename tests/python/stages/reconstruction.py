"""Reconstruction and AOD EDM/physics validation stages."""

from pathlib import Path
from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import run_physval, verify_aod_links_and_physics


@stage("reconstruction", deps=("verify_esd",), desc="Reconstruct ESD to AOD")
def stage_reconstruction(ctx: RunContext) -> None:
    """Run ``reco_trf.py`` to build CaloClusters, CaloRings, and Egamma objects.

    Dependencies: ``verify_esd``.
    Input: ``<out_dir>/Zee.ESD.root``.
    Output: ``<out_dir>/Zee.AOD.root``.
    """
    aod_dir = ctx.sample_dir("AOD")
    run_cmd(
        [
            "reco_trf.py",
            "-i", str(ctx.sample_dir("ESD")),
            "-o", str(aod_dir),
            "-nt", str(ctx.threads),
        ],
        ctx,
        "reconstruction",
    )
    aod_chunks = sorted(str(p) for p in aod_dir.glob("*.root"))
    if aod_chunks:
        run_cmd(["hadd", "-f", str(ctx.sample_file("AOD")), *aod_chunks], ctx, "reconstruction_merge", add_verbose=False)


@stage("verify_aod", deps=("reconstruction",), desc="Validate AOD links & shower shape physics")
def stage_verify_aod(ctx: RunContext) -> None:
    """Validate ``<Sample>_AOD`` Metadata, EDM link chain, and shower shape physics bounds.

    Dependencies: ``reconstruction``.
    Objective: ensure ``Egamma -> CaloCluster -> CaloCell`` and ``CaloRings -> CaloCluster``
    links are valid and shower shapes (``reta``, ``rphi``, ``eratio``, ``weta2``) stay physical.
    """
    verify_aod_links_and_physics(ctx.sample_dir("AOD"), expected_nov=ctx.nov, detector=ctx.detector)


@stage("physval", deps=("verify_aod",), in_all=False, desc="Physics validation against reference + PDF report")
def stage_physval(ctx: RunContext) -> None:
    """Compare AOD shower shape distributions against versioned JSON reference and emit PDF.

    Dependencies: ``verify_aod``.
    Reference: ``tests/references/<detector>_v<version>_<sample>_ref.json``.
    Report: ``<out_dir>/physval_report.pdf`` (always generated).
    """
    ref_name = f"{ctx.detector.lower()}_v{ctx.version}_{ctx.sample.lower()}_ref.json"
    ref_path = Path("tests/references") / ref_name
    run_physval(
        aod_path=ctx.sample_file("AOD"),
        ref_path=ref_path,
        pdf_path=ctx.path("physval_report.pdf"),
        detector=ctx.detector,
        version=ctx.version,
        sample=ctx.sample_prefix,
        seed=ctx.seed,
        nov=ctx.nov,
        update_ref=ctx.update_ref,
        review_ref=ctx.review_ref,
    )
