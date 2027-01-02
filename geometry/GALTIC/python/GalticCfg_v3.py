"""
GalticCfg_v3.py — Canonical GALTIC v3 geometry generator (ATLAS-parity 4π calorimeter).

Produces galtic_v3_geometry.json with all 43 ATLAS-parity volumes:
- 35 active calorimeter samplings (PSB, EMB1-3, TileCal1-3, TileExt1-3 A/B,
  PSE, EMEC1-3 A/B, HEC0-3 A/B, FCAL1-3 A/B)
- 8 dead material volumes (DM::Solenoid with 2T magnetic field, Polycone cryostats, cracks)

Runnable directly:
    python3 geometry/GALTIC/python/GalticCfg_v3.py -o geometry/GALTIC/data/galtic_v3_geometry.json
"""

from pathlib import Path
import json
import typer


def build_galtic_v3_dict(atlas_json_path: Path) -> dict:
    """Build GALTIC v3 geometry dictionary with 1:1 geometric parity to ATLAS."""
    data = json.loads(atlas_json_path.read_text(encoding="utf-8"))
    data["metadata"] = {
        "version": "3",
        "detector": "GALTIC",
        "description": (
            "General Argon Liquid and Tile Integrated Calorimeter v3 — "
            "ATLAS-parity 4π calorimeter (35 active + 8 dead volumes, HEC0, FCAL1-3, Polycone cryostats)"
        ),
    }
    return data


def main(
    output: Path = typer.Option(
        Path("geometry/GALTIC/data/galtic_v3_geometry.json"),
        "-o",
        "--output",
        help="Destination JSON path",
    ),
    atlas_ref: Path = typer.Option(
        Path("geometry/ATLAS/data/atlas_geometry.json"),
        "--atlas-ref",
        help="Canonical ATLAS geometry JSON reference",
    ),
) -> None:
    data = build_galtic_v3_dict(atlas_ref)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2), encoding="utf-8")
    n_vols = len(data.get("volumes", []))
    print(f"Generated GALTIC v3 geometry ({n_vols} volumes) -> {output}")


if __name__ == "__main__":
    typer.run(main)
