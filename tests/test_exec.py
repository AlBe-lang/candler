"""No-exec invariant: only _exec.py may start processes, and only allowlisted tools."""

import ast
from pathlib import Path

import pytest

from candler import _exec

SRC = Path(__file__).resolve().parents[1] / "src" / "candler"
FORBIDDEN_MODULES = {"subprocess", "pty", "pexpect", "multiprocessing"}
FORBIDDEN_CALLS = {"system", "popen", "spawnl", "spawnlp", "spawnv", "spawnvp", "execv", "execve", "execl",
                   "execlp", "execvp", "execvpe", "startfile", "posix_spawn", "posix_spawnp"}


def _violations(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [f"import {a.name}" for a in node.names if a.name.split(".")[0] in FORBIDDEN_MODULES]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in FORBIDDEN_MODULES:
            out.append(f"from {node.module} import")
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os" \
                and node.attr in FORBIDDEN_CALLS:
            out.append(f"os.{node.attr}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
            out.append(node.func.id)
    return out


def test_detector_catches_violations(tmp_path):
    p = tmp_path / "bad.py"
    p.write_text("import subprocess\nfrom pty import spawn\nimport os\nos.system('x')\nos.execv('a', [])\neval('1')\n")
    assert len(_violations(p)) == 5


def test_only_exec_module_starts_processes():
    bad = {}
    for p in SRC.rglob("*.py"):
        if p.name == "_exec.py":
            continue
        v = _violations(p)
        if v:
            bad[str(p.relative_to(SRC))] = v
    assert not bad, bad


@pytest.mark.parametrize("argv", [["bash", "-c", "echo hi"], ["sh"], ["python3", "x.py"], ["/usr/bin/git", "status"],
                                  ["node"], ["npx", "foo"], []])
def test_disallowed_commands_raise(argv):
    with pytest.raises(_exec.ExecNotAllowed):
        _exec.run(argv)


def test_allowlist_is_exactly_four():
    assert _exec.ALLOWED == {"ffmpeg", "ffprobe", "git"}
