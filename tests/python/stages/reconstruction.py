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
    run_cmd(
        [
            "reco_trf.py",
            "-i", str(ctx.path("Zee.ESD.root")),
            "-o", str(ctx.path("Zee.AOD.root")),
            "-nt", str(ctx.threads),
            "--merge",
        ],
        ctx,
        "reconstruction",
    )


@stage("verify_aod", deps=("reconstruction",), desc="Validate Zee.AOD.root links & shower shape physics")
def stage_verify_aod(ctx: RunContext) -> None:
    """Validate ``Zee.AOD.root`` Metadata, EDM link chain, and shower shape physics bounds.

    Dependencies: ``reconstruction``.
    Objective: ensure ``Egamma -> CaloCluster -> CaloCell`` and ``CaloRings -> CaloCluster``
    links are valid and shower shapes (``reta``, ``rphi``, ``eratio``, ``weta2``) stay physical.
    """
    verify_aod_links_and_physics(ctx.path("Zee.AOD.root"), expected_nov=ctx.nov, detector=ctx.detector)


@stage("physval", deps=("verify_aod",), in_all=False, desc="Physics validation against reference + PDF report")
def stage_physval(ctx: RunContext) -> None:
    """Compare AOD shower shape distributions against versioned JSON reference and emit PDF.

    Dependencies: ``verify_aod``.
    Reference: ``tests/references/<detector>_v<version>_zee_ref.json``.
    Report: ``<out_dir>/physval_report.pdf`` (always generated).
    """
    ref_name = f"{ctx.detector.lower()}_v{ctx.version}_zee_ref.json"
    ref_path = Path("tests/references") / ref_name
    run_physval(
        aod_path=ctx.path("Zee.AOD.root"),
        ref_path=ref_path,
        pdf_path=ctx.path("physval_report.pdf"),
        detector=ctx.detector,
        version=ctx.version,
        seed=ctx.seed,
        nov=ctx.nov,
        update_ref=ctx.update_ref,
        review_ref=ctx.review_ref,
    )
