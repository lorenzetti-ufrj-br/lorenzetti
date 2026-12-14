"""Unit test discovery and runner utilities for Lorenzetti."""

import time
import unittest
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT: Path = Path(__file__).resolve().parents[3]

UNIT_TEST_DIRS: List[str] = [
    "kernel/GaugiKernel/tests",
    "kernel/GeoKernel/tests",
    "events/CaloCell/tests",
    "events/CaloCluster/tests",
    "events/CaloHit/tests",
    "events/CaloRings/tests",
    "events/Egamma/tests",
    "events/EventInfo/tests",
    "events/SpacePoint/tests",
    "events/TruthParticle/tests",
    "geometry/GALTIC/tests",
    "geometry/ATLAS/tests",
    "magfield/MagField/tests",
    "reconstruction/calorimeter/CaloHitBuilder/tests",
    "reconstruction/calorimeter/CaloRingsBuilder/tests",
    "reconstruction/monitoring/tests",
    "tools/calorimeter/AtlasCaloHitTools/tests",
    "tools/calorimeter/CaloCellTools/tests",
    "tools/calorimeter/CaloClusterTools/tests",
    "tools/calorimeter/CaloHitTools/tests",
    "tools/calorimeter/CaloRingsTools/tests",
    "visualizer/tests",
    "tests/test_units/python",
]


def discover_and_run(package_filter: Optional[str] = None, verbosity: int = 2) -> int:
    """Discovers and executes unit tests across all registered Lorenzetti packages.

    Args:
        package_filter (Optional[str]): Optional substring to run only matching package paths.
        verbosity (int): Unittest runner verbosity level (default: 2).

    Returns:
        int: POSIX exit code (0 if all executed suites passed, 1 otherwise).
    """
    results: List[Tuple[str, bool, int, float]] = []
    overall_ok: bool = True

    for rel_dir in UNIT_TEST_DIRS:
        if package_filter and package_filter.lower() not in rel_dir.lower():
            continue
        abs_dir = REPO_ROOT / rel_dir
        if not abs_dir.is_dir():
            continue

        print(f"\n{'=' * 72}\n[UNITS] Running {rel_dir}\n{'=' * 72}", flush=True)
        t0 = time.monotonic()
        loader = unittest.TestLoader()
        suite = loader.discover(start_dir=str(abs_dir), pattern="test_*.py")
        runner = unittest.TextTestRunner(verbosity=verbosity)
        res = runner.run(suite)
        elapsed = time.monotonic() - t0
        ok = res.wasSuccessful()
        overall_ok = overall_ok and ok
        results.append((rel_dir, ok, res.testsRun, elapsed))

    print(f"\n{'=' * 72}\nUNIT TEST SUMMARY\n{'=' * 72}")
    for rel_dir, ok, count, elapsed in results:
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {rel_dir:<52} ({count:3d} tests, {elapsed:5.2f}s)")
    print("=" * 72)

    return 0 if overall_ok else 1


__all__ = ["REPO_ROOT", "UNIT_TEST_DIRS", "discover_and_run"]
