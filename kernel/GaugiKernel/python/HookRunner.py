"""
HookRunner.py - Unified hook execution helper for Lorenzetti CLI transforms (*_trf.py).

Supports both inline Python statements (e.g. "from x import y; y.w = True")
and Python script file paths (e.g. "my_pre_init.py" or "/path/to/hook.py").
"""

from pathlib import Path
from typing import Any, Dict, Optional

__all__ = ["run_hook"]


def run_hook(hook: Optional[str], context: Optional[Dict[str, Any]] = None) -> None:
    """
    Executes a CLI lifecycle hook (--pre-init, --pre-exec, or --post-exec).

    Args:
        hook: Inline Python code string or path to a `.py` script file.
              Empty strings or legacy `"''"`/`'""'` defaults are treated as no-ops.
        context: Optional execution namespace dict (e.g. `locals()` of the transform)
                 so hooks can inspect/modify `acc`, flags, or output paths.
    """
    if not hook:
        return
    cleaned = hook.strip()
    if not cleaned or cleaned in ("''", '""'):
        return

    ns: Dict[str, Any] = context if context is not None else {}

    # Detect a .py script path (single-line without semicolons)
    if "\n" not in cleaned and ";" not in cleaned and cleaned.endswith(".py"):
        script_path = Path(cleaned).expanduser()
        if not script_path.is_file():
            raise FileNotFoundError(f"Hook script not found: {script_path}")
        code = script_path.read_text(encoding="utf-8")
        ns["__file__"] = str(script_path.resolve())
        exec(compile(code, str(script_path), "exec"), ns)
        return

    exec(compile(cleaned, "<cli-hook>", "exec"), ns)
