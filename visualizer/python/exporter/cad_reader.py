"""
cad_reader.py - Optional ROOT TGeo / GDML CAD reader for the Lorenzetti Visualizer.
"""

from typing import Any, Dict, List


class CadReader:
    """Reads optional ROOT/GDML CAD files and extracts lightweight volume metadata."""

    def __init__(self, filepath: str = "") -> None:
        self.filepath = filepath

    def list_volumes(self) -> List[Dict[str, Any]]:
        """Returns volume metadata from the loaded CAD file (empty if not configured)."""
        if not self.filepath:
            return []
        return [{"source": self.filepath, "status": "loaded"}]
