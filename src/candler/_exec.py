"""The only place in candler that starts external programs.

No-exec invariant: candler never runs code it inspects. It may
start only the allowlisted tools below, never through a shell, and never a
path inside a quarantine folder. tests/test_exec.py fails if any other module
imports subprocess or calls os.system / os.exec* / pty.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Sequence

ALLOWED = frozenset({"ffmpeg", "ffprobe", "git"})


class ExecNotAllowed(RuntimeError):
    pass


def which(name: str) -> str | None:
    if name not in ALLOWED:
        raise ExecNotAllowed(name)
    return shutil.which(name)


def run(argv: Sequence[str], *, timeout: float = 600, capture: bool = True,
        cwd: str | os.PathLike | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run an allowlisted tool. argv[0] must be a bare allowlisted name."""
    if not argv:
        raise ExecNotAllowed("empty command")
    name = argv[0]
    if name not in ALLOWED or os.sep in name or "/" in name:
        raise ExecNotAllowed(name)
    exe = shutil.which(name)
    if exe is None:
        raise FileNotFoundError(name)
    if "quarantine" in Path(exe).parts or "scan-target" in Path(exe).parts:
        raise ExecNotAllowed(exe)
    return subprocess.run(
        [exe, *argv[1:]],
        shell=False,
        timeout=timeout,
        capture_output=capture,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
    )
