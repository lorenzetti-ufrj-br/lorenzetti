"""Dashboard settings loaded from environment variables (GEOVIEW_*)."""

from pydantic import BaseModel


class DashboardSettings(BaseModel):
    api_url: str = "http://127.0.0.1:8051"
    host: str = "127.0.0.1"
    port: int = 8050
    debug: bool = False
