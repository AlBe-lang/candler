"""`candler guard`: Claude Code PreToolUse hook.

Reads the hook JSON on stdin and prints a decision. It acts only while an
inspection is in progress (the marker written by `candler collect`, removed by
a passing `candler check` or `candler end`, ignored after active_ttl_hours).

Limits: it sees the command string only. Obfuscated commands can get past it;
real isolation is a sandbox's job.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from candler import config, runs

_START = r"(^|[;&|(`\s])"


def _has(cmd: str, pattern: str) -> bool:
    return re.search(pattern, cmd) is not None


def decide(event: dict, cfg: config.Config) -> tuple[str, str] | None:
    """Return (decision, reason) or None to allow. decision is 'deny' or 'ask'."""
    active = runs.active(cfg.runs_dir, cfg.active_ttl_hours)
    if active is None:
        return None
    tool = event.get("tool_name") or "Bash"
    ti = event.get("tool_input") or {}

    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        f = ti.get("file_path") or ti.get("notebook_path") or ""
        try:
            target = Path(f).expanduser().resolve()
            root = cfg.runs_dir.expanduser().resolve()
            if target == root or root in target.parents:
                return None
        except (OSError, ValueError):
            pass
        return "deny", f"no file writes outside {cfg.runs_dir} during an inspection: {f}"

    cmd = ti.get("command") or ""
    if not cmd:
        return None

    if _has(cmd, _START + r"npm\s+pack\s.*--ignore-scripts"):
        return None
    rules = [
        (_START + r"(npx|pnpx|bunx|uvx|pipx)\s", "no npx / uvx / pipx before the verdict"),
        (_START + r"(npm|pnpm|yarn|bun)\s+(i|install|add|ci|exec|x|dlx|run|run-script|start|test)(\s|$)",
         "no package installs or package scripts before the verdict"),
        (_START + r"npm\s+pack", "npm pack needs --ignore-scripts"),
        (_START + r"(pip3?|python3?\s+-m\s+pip|uv\s+pip)\s+(install|download)",
         "no pip install/download before the verdict (sdists run setup.py while downloading)"),
        (r"(curl|wget)[^|]*\|\s*(sudo\s+)?(ba|z|da)?sh", "no piping a remote script into a shell"),
        (_START + r"(node|python[0-9.]*|bash|sh|zsh|ruby|perl|deno|bun|tsx|ts-node|source)\s+(-\S+\s+)*[\"']?[^\s\"']*[/\\](quarantine|scan-target)[/\\]",
         "never run code from quarantine"),
    ]
    for pat, why in rules:
        if _has(cmd, pat):
            return "deny", why
    if _has(cmd, r"(^|[;&|(`])\s*\./\S") and _has(cmd, r"(quarantine|scan-target)"):
        return "deny", "never run executables from quarantine"
    if _has(cmd, r"(quarantine|scan-target)") and _has(cmd, _START + r"(make|cargo|go\s+(run|build|test)|gradle|mvn|docker|cmake)(\s|$)"):
        return "deny", "never build or run inside quarantine"
    if _has(cmd, _START + r"git\s+(-c\s+\S+\s+)*clone"):
        return "deny", "clone with `candler fetch-repo`, not git clone"
    if _has(cmd, r"--cookies(-from-browser)?"):
        allowed = f"{cfg.cookies.browser}:{cfg.cookies.profile}" if cfg.cookies_usable else None
        if not allowed or allowed not in cmd:
            return "deny", "login cookies only from the configured secondary profile"
    if _has(cmd, _START + r"brew\s+install"):
        return "ask", "brew install during an inspection: confirm it is a collection tool"
    return None


def main(stdin=None, stdout=None) -> int:
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    try:
        event = json.load(stdin)
    except ValueError:
        return 0
    cfg = config.load()
    res = decide(event, cfg)
    if res is None:
        return 0
    decision, why = res
    active = runs.active(cfg.runs_dir, cfg.active_ttl_hours)
    reason = f"[candler] {why} (inspecting: {active}; when finished: `candler end`)"
    json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                      "permissionDecisionReason": reason}}, stdout)
    return 0
