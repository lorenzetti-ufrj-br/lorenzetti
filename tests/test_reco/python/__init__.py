"""Shared helper utilities for Lorenzetti end-to-end reconstruction sequence tests."""

from dataclasses import dataclass
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import ROOT


@dataclass(frozen=True)
class RecoTestConfig:
    """Configuration for end-to-end reconstruction sequence tests."""

    detector: str = "galtic"
    version: int = 2
    nov: int = 5

    @property
    def label(self) -> str:
        """Human-readable detector/version label (e.g., 'GALTIC (version 2)')."""
        return f"{self.detector.upper()} (version {self.version})"


def get_reco_config() -> RecoTestConfig:
    """Reads RecoTestConfig from environment variables with defaults (galtic, version=2, nov=5).

    Returns:
        RecoTestConfig: Active detector, integer version, and number of events.
    """
    detector = os.environ.get("LORENZETTI_TEST_DETECTOR", "galtic").strip().lower()
    version = int(os.environ.get("LORENZETTI_TEST_VERSION", "2"))
    nov = int(os.environ.get("LORENZETTI_TEST_NOV", "5"))
    return RecoTestConfig(detector=detector, version=version, nov=nov)


def get_session_dir() -> Tuple[Path, Optional[tempfile.TemporaryDirectory]]:
    """Returns the shared session directory for reco tests.

    Priority:
      1. ``LORENZETTI_TEST_SESSION_DIR`` (set by ``test_reco.py`` for artifact sharing).
      2. ``LORENZETTI_TEST_OUTPUT_DIR`` (persists artifacts across runs).
      3. A fresh ``TemporaryDirectory`` (when running a single test file standalone).

    Returns:
        Tuple[Path, Optional[tempfile.TemporaryDirectory]]: Session root directory and
            optional ``TemporaryDirectory`` handle (``None`` when externally managed).
    """
    session_env = os.environ.get("LORENZETTI_TEST_SESSION_DIR")
    if session_env:
        root = Path(session_env)
        root.mkdir(parents=True, exist_ok=True)
        return root, None

    output_env = os.environ.get("LORENZETTI_TEST_OUTPUT_DIR")
    if output_env:
        root = Path(output_env)
        root.mkdir(parents=True, exist_ok=True)
        return root, None

    tmp = tempfile.TemporaryDirectory(prefix="lzt_reco_session_")
    return Path(tmp.name), tmp


def stage_dir(session_root: Path, tier: str) -> Path:
    """Creates and returns a tier subdirectory (evt, hit, esd, aod, ntuple, parquet, monitoring)."""
    path = session_root / tier
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_cli(
    cmd: List[str],
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Executes a CLI command and returns the completed process."""
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        env=env,
        capture_output=True,
        text=True,
    )


def assert_root_tree(
    file_path: Path,
    tree_name: str,
    min_entries: int = 1,
    exact_entries: Optional[int] = None,
) -> int:
    """Validates a ROOT file and checks the entry count of a specified TTree."""
    assert file_path.is_file(), f"Expected ROOT file does not exist: {file_path}"
    tfile = ROOT.TFile.Open(str(file_path), "READ")
    assert tfile is not None and not tfile.IsZombie(), f"ROOT file is corrupted (Zombie): {file_path}"
    try:
        tree = tfile.Get(tree_name)
        assert tree is not None, f"TTree '{tree_name}' not found in {file_path}"
        entries = int(tree.GetEntries())
        if exact_entries is not None:
            assert entries == exact_entries, (
                f"Expected exactly {exact_entries} entries in '{tree_name}' ({file_path}), got {entries}"
            )
        else:
            assert entries >= min_entries, (
                f"Expected at least {min_entries} entries in '{tree_name}' ({file_path}), got {entries}"
            )
        return entries
    finally:
        tfile.Close()


def ensure_stage(
    output_file: Path,
    cmd: List[str],
    tree_name: str,
    min_entries: int = 1,
    exact_entries: Optional[int] = None,
) -> int:
    """Reuses ``output_file`` if it already exists and passes ROOT validation; otherwise runs ``cmd``.

    Args:
        output_file (Path): Target ROOT artifact path.
        cmd (List[str]): CLI command to produce ``output_file`` if missing.
        tree_name (str): TTree name to validate.
        min_entries (int): Minimum expected entries.
        exact_entries (Optional[int]): Exact expected entries (if set).

    Returns:
        int: Number of entries in the validated TTree.
    """
    if output_file.is_file():
        try:
            return assert_root_tree(
                output_file, tree_name, min_entries=min_entries, exact_entries=exact_entries
            )
        except AssertionError:
            pass

    output_file.parent.mkdir(parents=True, exist_ok=True)
    res = run_cli(cmd)
    assert res.returncode == 0, f"Command {' '.join(cmd)} failed:\n{res.stderr}\n{res.stdout}"
    return assert_root_tree(output_file, tree_name, min_entries=min_entries, exact_entries=exact_entries)


def assert_parquet_file(file_path: Path, min_rows: int = 1) -> int:
    """Validates an Apache Parquet file using PyArrow."""
    import pyarrow.parquet as pq

    assert file_path.is_file(), f"Expected Parquet file does not exist: {file_path}"
    table = pq.read_table(str(file_path))
    num_rows = int(table.num_rows)
    assert num_rows >= min_rows, f"Expected at least {min_rows} rows in {file_path}, got {num_rows}"
    return num_rows
