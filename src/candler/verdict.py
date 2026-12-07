"""`candler verdict <run>`: rule-based verdict from findings.json.

findings.json:
{"targets": [{
  "name": "owner/repo or technique name",
  "kind": "code | prompt | app | info",
  "claim_ids": ["c1"],
  "existence": "confirmed | partial | no-source | impersonation | unmeasured",
  "findings": [{"severity": "CRITICAL|HIGH|MEDIUM|LOW", "real": true, "where": "file:line", "desc": "..."}],
  "flags": {"overbroad_permission": false, "unpinned_global_install": false, "env_conflict": false,
            "auto_hooks": false, "default_telemetry": false, "unverifiable_binary": false},
  "prompt_reproduced": null,
  "scan": "scan-<name>.txt",
  "install_analysis": "what / where / pinned / auto-run",
  "read": ["SKILL.md"],
  "scores": {"existence": 2, "source": 2, "permissions": 2, "network": 2, "injection": 2, "fit": 2},
  "security": {"personal_data": "safe", "credentials": "safe", "install_exec": "safe", "malware": "safe",
               "outbound": "safe", "notes": {"credentials": "why"}}
}]}
security values: safe | caution | danger | unknown. danger → discard; caution or unknown → use with conditions.
Korean values (확인됨, 부분 확인, ...) are accepted too.
"""

from __future__ import annotations

from pathlib import Path

from candler import runs

EXISTENCE = {"confirmed", "partial", "no-source", "impersonation", "unmeasured"}
EXISTENCE_ALIASES = {"확인됨": "confirmed", "부분 확인": "partial", "출처 없음": "no-source",
                     "사칭 의심": "impersonation", "미측정": "unmeasured"}
FLAGS = ("overbroad_permission", "unpinned_global_install", "env_conflict", "auto_hooks",
         "default_telemetry", "unverifiable_binary")
SECURITY_KEYS = ("personal_data", "credentials", "install_exec", "malware", "outbound")
SECURITY_STATUS = ("safe", "caution", "danger", "unknown")
SCORE_KEYS = ("existence", "source", "permissions", "network", "injection", "fit")
SCORE_ALIASES = {"실존성": "existence", "출처 신뢰도": "source", "권한 범위": "permissions", "외부 통신": "network",
                 "인젝션·숨은 지시": "injection", "내 환경 적합성": "fit", "유용성": "fit"}


def norm_existence(v: str | None) -> str | None:
    return EXISTENCE_ALIASES.get(v, v) if v else v


def norm_scores(s: dict | None) -> dict:
    return {SCORE_ALIASES.get(k, k): v for k, v in (s or {}).items()}


def decide(t: dict) -> tuple[str, list[str]]:
    """Return (verdict_key, reason_keys). Reasons are keys like 'reason.partial' or 'flag.auto_hooks'."""
    kind = t.get("kind")
    ex = norm_existence(t.get("existence"))
    real = [f for f in t.get("findings", []) if f.get("real")]
    crit = [f for f in real if f.get("severity") == "CRITICAL"]
    high = [f for f in real if f.get("severity") == "HIGH"]
    flags = [f"flag.{k}" for k, v in (t.get("flags") or {}).items() if v]
    sec = t.get("security") or {}
    sec_bad = [f"sec.{k}.{sec[k]}" for k in SECURITY_KEYS if sec.get(k) in ("caution", "unknown")]
    sec_danger = [f"sec.{k}.danger" for k in SECURITY_KEYS if sec.get(k) == "danger"]
    if ex not in EXISTENCE:
        return "input-error", [f"bad existence: {t.get('existence')}"]
    if kind == "code":
        if crit or sec_danger:
            return "discard", (["reason.real_critical"] if crit else []) + sec_danger
        if ex in ("no-source", "impersonation"):
            return "discard", [f"existence.{ex}"]
        why = sec_bad[:]
        if high:
            why.append("reason.real_high")
        if ex in ("partial", "unmeasured"):
            why.append(f"existence.{ex}")
        why += flags
        return ("fix", why) if why else ("install", ["reason.clean"])
    if kind == "prompt":
        if crit or high:
            return "discard", ["reason.risky_instruction"]
        r = t.get("prompt_reproduced")
        if r is True:
            return "use", ["reason.reproduced"] + flags
        if r is False:
            return "discard", ["reason.not_reproduced"]
        return "hold", ["reason.not_tried"]
    if kind == "app":
        return "out-of-scope", ["reason.app"] + ([f"existence.{ex}"] if ex != "confirmed" else [])
    if kind == "info":
        return {"confirmed": "accurate", "partial": "partly-inaccurate", "unmeasured": "unknown"}.get(ex, "inaccurate"), [f"existence.{ex}"]
    return "input-error", [f"bad kind: {kind}"]


def checks(t: dict) -> list[tuple[str, bool]]:
    """The rule checks behind decide(), as (key, passed). All passed means the best verdict for that kind."""
    kind = t.get("kind")
    ex = norm_existence(t.get("existence"))
    real = [f for f in t.get("findings", []) if f.get("real")]
    sev = {f.get("severity") for f in real}
    flags = t.get("flags") or {}
    if kind == "code":
        sec = t.get("security") or {}
        return ([(f"rule.sec.{k}", sec.get(k) == "safe") for k in SECURITY_KEYS if k in sec]
                + [("rule.existence", ex == "confirmed"), ("rule.no_critical", "CRITICAL" not in sev),
                   ("rule.no_high", "HIGH" not in sev)] + [(f"rule.{k}", not flags.get(k)) for k in FLAGS])
    if kind == "prompt":
        return [("rule.no_risky_instruction", not ({"CRITICAL", "HIGH"} & sev)),
                ("rule.reproduced", t.get("prompt_reproduced") is True)]
    return [("rule.existence", ex == "confirmed")]


def compute(run: Path) -> list[dict]:
    data = runs.read_json(run / "findings.json")
    out = []
    for t in data.get("targets", []):
        v, why = decide(t)
        out.append({"name": t.get("name"), "kind": t.get("kind"), "verdict": v, "why": why})
    runs.write_json(run / "verdict.json", {"targets": out})
    return out
