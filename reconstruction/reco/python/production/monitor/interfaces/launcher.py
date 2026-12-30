"""Single-process FastAPI/Uvicorn launcher for the Production Monitor."""

from pathlib import Path
import uvicorn
from .api.app import create_app


def launch_monitor(
    root_dir: Path,
    host: str = "127.0.0.1",
    port: int = 8060,
    read_only: bool = False,
) -> None:
    app = create_app(root_dir=root_dir, read_only=read_only)
    print(f"Lorenzetti Production Monitor (BigPanDA-lite) -> http://{host}:{port}")
    print(f"Monitoring root: {Path(root_dir).resolve()} (read_only={read_only})")
    uvicorn.run(app, host=host, port=port, log_level="info")
