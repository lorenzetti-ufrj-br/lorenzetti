#!/usr/bin/env python3
"""
generate_galtic_geometry.py - Generates canonical galtic_v1_geometry.json and galtic_v2_geometry.json.
"""

import argparse
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_SCRIPT_DIR, "../../.."))

for p in [
    os.path.join(_REPO_ROOT, "build", "python"),
    os.path.join(_REPO_ROOT, "kernel", "GaugiKernel", "python"),
    os.path.join(_REPO_ROOT, "kernel", "GeoKernel", "python"),
    os.path.join(_REPO_ROOT, "geometry", "GALTIC", "python"),
    os.path.join(_REPO_ROOT, "events", "CaloCell", "python"),
    _REPO_ROOT,
]:
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

from GALTIC import GalticDetectorConstruction


def main() -> None:
    """Generates galtic_v1_geometry.json and galtic_v2_geometry.json."""
    default_out = os.path.abspath(os.path.join(_REPO_ROOT, "..", "lorenzetti-files", "geometry", "GALTIC"))
    if not os.path.isdir(os.path.dirname(os.path.dirname(default_out))):
        default_out = os.path.abspath(os.path.join(_REPO_ROOT, "build", "data", "GALTIC"))

    parser = argparse.ArgumentParser(description="Generate canonical GALTIC v1 and v2 JSON geometry files.")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=default_out,
        help="Destination directory for galtic_v1_geometry.json and galtic_v2_geometry.json.",
    )
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    for version in (1, 2):
        output_path = os.path.join(args.output_dir, f"galtic_v{version}_geometry.json")
        print(f"Generating canonical GALTIC Version={version} geometry: {output_path}")
        det = GalticDetectorConstruction(Name="GALTIC", Version=version, GeometryFile="")
        det.save(output_path)
        print(
            f"  -> OK: {len(det.samplings)} sampling layers and "
            f"{len(det.dead_materials)} dead material volumes."
        )


if __name__ == "__main__":
    main()
