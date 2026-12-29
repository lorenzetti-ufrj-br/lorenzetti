"""Event generation stages and immediate EVT kinematic validators.

Each generator stage writes an EVT ROOT file into ``ctx.out_dir`` and is
immediately paired with a ``verify_evt_*`` stage that validates entry count,
finite kinematics, and process-specific particle content.
"""

from lzt_tests.registry import RunContext, run_cmd, stage
from lzt_tests.validators import verify_evt


@stage("generation", desc="Generate signal/background EVT events (Zee or JF17)")
def stage_generation(ctx: RunContext) -> None:
    """Generate ``ctx.nov`` events for ``ctx.sample`` ('zee' or 'jf17') using Pythia8.

    Dependencies: none.
    Output: ``<out_dir>/<Sample>.EVT.root``.
    """
    gen_cmd = "gen_jets.py" if ctx.sample.lower() == "jf17" else "gen_zee.py"
    run_cmd(
        [
            gen_cmd,
            "--nov", str(ctx.nov),
            "--seed", str(ctx.seed),
            "-nt", str(ctx.threads),
            "--merge",
            "-o", str(ctx.sample_file("EVT")),
        ],
        ctx,
        "generation",
    )


@stage("verify_evt_zee", deps=("generation",), desc="Validate generated EVT kinematics")
def stage_verify_evt_zee(ctx: RunContext) -> None:
    """Verify generated EVT entry count, finite kinematics, and process-specific content.

    Dependencies: ``generation``.
    Objective: catch generator regressions or empty/NaN truth records before Geant4.
    """
    proc = "jets" if ctx.sample.lower() == "jf17" else "zee"
    verify_evt(ctx.sample_file("EVT"), expected_nov=ctx.nov, process=proc)


@stage("gen_minbias", desc="Generate MinBias pileup EVT events")
def stage_gen_minbias(ctx: RunContext) -> None:
    """Generate 2 minimum-bias pileup events (single bunch crossing ``bc=0``).

    Dependencies: none.
    Output: ``<out_dir>/mb.EVT.root``.
    """
    run_cmd(
        [
            "gen_minbias.py",
            "--nov", "2",
            "--pileup-per-bunch-crossing", "1",
            "--bc-id-start", "0",
            "--bc-id-end", "0",
            "--eta-max", "2.5",
            "-o", str(ctx.path("mb.EVT.root")),
        ],
        ctx,
        "gen_minbias",
    )


@stage("verify_evt_minbias", deps=("gen_minbias",), desc="Validate mb.EVT.root kinematics")
def stage_verify_evt_minbias(ctx: RunContext) -> None:
    """Verify ``mb.EVT.root`` has 2 valid events with finite particle kinematics.

    Dependencies: ``gen_minbias``.
    """
    verify_evt(ctx.path("mb.EVT.root"), expected_nov=2, process="minbias")


@stage("gen_jets", in_all=False, desc="Generate JF17 dijet EVT events")
def stage_gen_jets(ctx: RunContext) -> None:
    """Generate 2 JF17 dijet background events (standalone generator check).

    Dependencies: none.
    Output: ``<out_dir>/JF17.EVT.root``.
    """
    run_cmd(["gen_jets.py", "--nov", "2", "-o", str(ctx.path("JF17.EVT.root"))], ctx, "gen_jets")


@stage("verify_evt_jets", deps=("gen_jets",), in_all=False, desc="Validate JF17.EVT.root kinematics")
def stage_verify_evt_jets(ctx: RunContext) -> None:
    """Verify ``JF17.EVT.root`` entry count and finite jet kinematics.

    Dependencies: ``gen_jets``.
    """
    verify_evt(ctx.path("JF17.EVT.root"), expected_nov=2, process="jets")


@stage("gen_single", in_all=False, desc="Generate single Electron EVT events")
def stage_gen_single(ctx: RunContext) -> None:
    """Generate 10 single-electron particle-gun events in ``0 <= eta <= 1.8``.

    Dependencies: none.
    Output: ``<out_dir>/Electron.EVT.root``.
    """
    run_cmd(
        [
            "gen_single.py",
            "-p", "Electron",
            "--eta-min", "0",
            "--eta-max", "1.8",
            "--nov", "10",
            "-o", str(ctx.path("Electron.EVT.root")),
        ],
        ctx,
        "gen_single",
    )


@stage("verify_evt_single", deps=("gen_single",), in_all=False, desc="Validate Electron.EVT.root kinematics")
def stage_verify_evt_single(ctx: RunContext) -> None:
    """Verify ``Electron.EVT.root`` has 10 valid single-electron events.

    Dependencies: ``gen_single``.
    """
    verify_evt(ctx.path("Electron.EVT.root"), expected_nov=10, process="single")


@stage("gen_overlapped_zee", in_all=False, desc="Generate Overlapped Zee EVT events")
def stage_gen_overlapped_zee(ctx: RunContext) -> None:
    """Generate ``ctx.nov`` overlapped Z -> e+e- events (boosted/close-by check).

    Dependencies: none.
    Output: ``<out_dir>/OverlappedZee.EVT.root``.
    """
    run_cmd(
        ["gen_overlapped_zee.py", "--nov", str(ctx.nov), "-o", str(ctx.path("OverlappedZee.EVT.root"))],
        ctx,
        "gen_overlapped_zee",
    )


@stage("verify_evt_overlapped_zee", deps=("gen_overlapped_zee",), in_all=False, desc="Validate OverlappedZee.EVT.root")
def stage_verify_evt_overlapped_zee(ctx: RunContext) -> None:
    """Verify ``OverlappedZee.EVT.root`` entry count, kinematics, and electrons.

    Dependencies: ``gen_overlapped_zee``.
    """
    verify_evt(ctx.path("OverlappedZee.EVT.root"), expected_nov=ctx.nov, process="overlapped_zee")
