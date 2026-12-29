"""
DataPath.py - Centralized data path resolution for Lorenzetti build/data assets.

All package configuration and calibration files downloaded via CMake `gaugi_download()`
reside under `build/data/<Package>/<Filename>` (exposed via `LORENZETTI_DATA_DIR`).
"""

from pathlib import Path
import os

__all__ = ["get_data_root", "get_package_data_dir", "get_data_file"]


def get_data_root() -> str:
    """Returns the base `build/data` directory (`LORENZETTI_DATA_DIR`)."""
    env_dir = os.environ.get("LORENZETTI_DATA_DIR")
    if env_dir and os.path.isdir(env_dir):
        return os.path.abspath(env_dir)

    repo_root = Path(__file__).resolve().parents[3]
    build_data = repo_root / "build" / "data"
    return str(build_data)


def get_package_data_dir(Package: str) -> str:
    """Returns `build/data/<Package>`."""
    return os.path.join(get_data_root(), Package)


def get_data_file(Package: str, Filename: str, MustExist: bool = False) -> str:
    """
    Resolves a configuration/data file under `build/data/<Package>/<Filename>`.

    If `Filename` is already an existing file path, returns its absolute path directly.
    Otherwise searches `build/data/<Package>/`, package-specific `LORENZETTI_<PKG>_DATA_DIR`,
    `build/data/GeoKernel/`, and (as a local development fallback) `../lorenzetti-files`.
    """
    if not Filename:
        return ""
    if os.path.isfile(Filename):
        return os.path.abspath(Filename)

    basename = os.path.basename(Filename)
    pkg_env = os.environ.get(f"LORENZETTI_{Package.upper()}_DATA_DIR", "")
    repo_root = Path(__file__).resolve().parents[3]

    lorenzetti_files = repo_root.parent / "lorenzetti-files"
    candidates = [
        os.path.join(get_package_data_dir(Package), Filename),
        os.path.join(get_package_data_dir(Package), basename),
        os.path.join(pkg_env, Filename) if pkg_env else "",
        os.path.join(pkg_env, basename) if pkg_env else "",
        os.path.join(get_package_data_dir("GeoKernel"), basename),
        str(lorenzetti_files / "geometry" / Package / basename),
        str(lorenzetti_files / "calorimeter" / "pulses" / basename),
        str(lorenzetti_files / "generator" / "pythia8" / basename),
        str(repo_root / "geometry" / Package / "data" / basename),
        str(repo_root / "kernel" / Package / "data" / basename),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return os.path.abspath(path)

    default_path = os.path.join(get_package_data_dir(Package), Filename)
    if MustExist:
        raise FileNotFoundError(
            f"Data file '{Filename}' not found for package '{Package}' under '{get_data_root()}'. "
            f"Run 'cmake' / 'make' to download assets via gaugi_download()."
        )
    return default_path
