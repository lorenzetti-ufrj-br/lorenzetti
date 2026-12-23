"""Reconstruction and AOD EDM/physics validation stages."""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_aod_links_and_physics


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
