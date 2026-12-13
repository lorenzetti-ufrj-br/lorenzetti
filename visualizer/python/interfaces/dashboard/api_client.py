"""HTTP client bridging the Dash UI to the FastAPI backend (mirrors moda-hub HubApi)."""

from typing import Any, Dict, Optional
import httpx


class GeoViewApi:
    """Thin httpx client for Lorenzetti GeoView FastAPI endpoints."""

    def __init__(self, base_url: str, timeout_s: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._timeout = timeout_s

    def get_geometry(self) -> Dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.get(f"{self.base_url}/api/geometry")
            r.raise_for_status()
            return r.json()

    def events_info(self) -> Dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.get(f"{self.base_url}/api/events/info")
            r.raise_for_status()
            return r.json()

    def load_event_file(self, filepath: str) -> Dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self.base_url}/api/events/load", json={"filepath": filepath})
            r.raise_for_status()
            return r.json()

    def get_event(self, event_idx: int, min_energy_mev: float = 50.0) -> Dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.get(
                f"{self.base_url}/api/events/{event_idx}",
                params={"min_energy_mev": min_energy_mev},
            )
            r.raise_for_status()
            return r.json()

    def export_figure(self, payload: Dict[str, Any]) -> tuple[bytes, str]:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{self.base_url}/api/export", json=payload)
            r.raise_for_status()
            return r.content, r.headers.get("content-type", "application/pdf")

    def save_layout(self, name: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.post(f"{self.base_url}/api/layouts/{name}", json=payload)
            r.raise_for_status()
            return r.json()

    def load_layout(self, name: str) -> Optional[Dict[str, Any]]:
        with httpx.Client(timeout=self._timeout) as client:
            r = client.get(f"{self.base_url}/api/layouts/{name}")
            r.raise_for_status()
            return r.json()
