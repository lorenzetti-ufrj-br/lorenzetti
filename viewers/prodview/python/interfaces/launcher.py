"""Single-process FastAPI/Uvicorn launcher for the Production Monitor."""

from pathlib import Path
from typing import Optional
import uvicorn
from .api.app import create_app


def launch_monitor(
    root_dir: Path,
    host: str = "127.0.0.1",
    port: int = 8060,
    read_only: bool = False,
    dev_theme: bool = False,
    theme_path: Optional[Path] = None,
) -> None:
    app = create_app(root_dir=root_dir, read_only=read_only, dev_theme=dev_theme, theme_path=theme_path)
    print(f"Lorenzetti Production Monitor (BigPanDA-lite) -> http://{host}:{port}")
    print(f"Monitoring root: {Path(root_dir).resolve()} (read_only={read_only}, dev_theme={dev_theme})")
    uvicorn.run(app, host=host, port=port, log_level="info")
