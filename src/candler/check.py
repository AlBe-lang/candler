"""`candler check <run>`: refuse to call a run done until every required piece is there."""

from __future__ import annotations

import re
from pathlib import Path

from candler import runs, verdict
from candler.i18n import t

SECTIONS = {
    "claims": ("주장 목록", "Claims"),
    "scores": ("점수표", "Scores"),
    "findings": ("발견 사항", "Findings"),
    "where": ("어디에 쓰면 좋은가", "Where it fits"),
    "install": ("설치·사용 방법", "How to install"),
    "unverified": ("검증하지 못한 것", "What could not be verified"),
}
NOT_APPLICABLE = ("검증 대상 아님", "Not applicable")
CLAIM_STATUS = verdict.EXISTENCE | set(verdict.EXISTENCE_ALIASES)


def _heading(md: str, names: tuple[str, ...]) -> re.Match | None:
    alt = "|".join(re.escape(n) for n in names)
    return re.search(rf"^#+\s*(?:{alt})\b.*$", md, re.M)


def _section_body(md: str, names: tuple[str, ...]) -> str:
    m = _heading(md, names)
    if not m:
        return ""
    rest = md[m.end():]
    nxt = re.search(r"^#+\s", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def verdict_names(key: str) -> tuple[str, str]:
    return t(f"verdict.{key}", "ko"), t(f"verdict.{key}", "en")


def check(run: Path, lang: str = "en") -> tuple[list[str], list[str]]:
    oks: list[str] = []
    fails: list[str] = []

    def ok(cond: bool, good: str, bad: str) -> bool:
        (oks if cond else fails).append(good if cond else bad)
        return cond

    def load(name: str):
        p = run / name
        if not p.exists():
            return None
        try:
            return runs.read_json(p)
        except ValueError as e:
            fails.append(t("check.bad_json", lang, name=name, err=e))
            return None

    st = load("state.json")
    if ok(st is not None, t("check.state_ok", lang), t("check.state_missing", lang)):
        status = (st.get("collect") or {}).get("status")
        ok(status == "done", t("check.collect_ok", lang), t("check.collect_bad", lang, status=status))

    cl = load("claims.json")
    idx = run.parent / "index.md"
    in_index = idx.exists() and run.name in idx.read_text(encoding="utf-8")
    rp = run / "report.md"
    md = rp.read_text(encoding="utf-8") if rp.exists() else ""

    # Not applicable: a post with no AI technique at all
    if cl and cl.get("not_applicable"):
        ok(len(str(cl["not_applicable"]).strip()) >= 20, t("check.na_reason_ok", lang), t("check.na_reason_short", lang))
        ok(any(n in md for n in NOT_APPLICABLE), t("check.na_report_ok", lang), t("check.na_report_missing", lang))
        ok(in_index, t("check.index_ok", lang), t("check.index_missing", lang, run=run.name))
        return oks, fails

    sheets = sorted((run / "frames").glob("sheet_*.png"))
    if sheets:
        stp = run / "screen_text.md"
        text = stp.read_text(encoding="utf-8") if stp.exists() else ""
        lines = [ln for ln in text.splitlines()
                 if ln.strip() and not ln.startswith("#") and not ln.strip().startswith("<!--")]
        ok(len(lines) >= 3, t("check.screen_ok", lang, n=len(lines)), t("check.screen_empty", lang, n=len(sheets)))
        unread = [s.stem for s in sheets if s.stem not in text]
        ok(not unread, t("check.sheets_ok", lang), t("check.sheets_unread", lang, names=", ".join(unread)))

    if ok(cl is not None, t("check.claims_ok", lang), t("check.claims_missing", lang)):
        claims = cl.get("claims", [])
        ok(len(claims) > 0, t("check.claims_n", lang, n=len(claims)), t("check.claims_zero", lang))
        bad = [c.get("id", "?") for c in claims if c.get("status") not in CLAIM_STATUS]
        ok(not bad, t("check.status_ok", lang), t("check.status_bad", lang, ids=", ".join(bad)))
        noev = [c.get("id", "?") for c in claims if not c.get("evidence")]
        ok(not noev, t("check.evidence_ok", lang), t("check.evidence_missing", lang, ids=", ".join(noev)))

    fd = load("findings.json")
    vd: list[dict] = []
    if ok(fd is not None, t("check.findings_ok", lang), t("check.findings_missing", lang)):
        targets = fd.get("targets", [])
        ok(len(targets) > 0, t("check.targets_n", lang, n=len(targets)), t("check.targets_zero", lang))
        ids = {c.get("id") for c in (cl or {}).get("claims", [])}
        for tg in targets:
            n = tg.get("name", "?")
            miss = [i for i in tg.get("claim_ids", []) if i not in ids]
            ok(not miss, t("check.t_claims_ok", lang, n=n), t("check.t_claims_bad", lang, n=n, ids=miss))
            if tg.get("kind") == "code":
                sc = tg.get("scan")
                ok(bool(sc) and (run / sc).is_file() and (run / sc).stat().st_size > 0,
                   t("check.t_scan_ok", lang, n=n), t("check.t_scan_missing", lang, n=n, f=sc))
                ok(bool((tg.get("install_analysis") or "").strip()),
                   t("check.t_install_ok", lang, n=n), t("check.t_install_missing", lang, n=n))
                ok(bool(tg.get("read")), t("check.t_read_ok", lang, n=n), t("check.t_read_missing", lang, n=n))
                ok(isinstance(tg.get("flags"), dict), t("check.t_flags_ok", lang, n=n), t("check.t_flags_missing", lang, n=n))
                sec = tg.get("security") or {}
                ok(all(sec.get(k) in verdict.SECURITY_STATUS for k in verdict.SECURITY_KEYS),
                   t("check.t_security_ok", lang, n=n), t("check.t_security_missing", lang, n=n))
                s6 = verdict.norm_scores(tg.get("scores"))
                ok(set(s6) == set(verdict.SCORE_KEYS) and all(v in (0, 1, 2) for v in s6.values()),
                   t("check.t_scores_ok", lang, n=n), t("check.t_scores_bad", lang, n=n))
            if tg.get("kind") == "prompt":
                ok("prompt_reproduced" in tg, t("check.t_repro_ok", lang, n=n), t("check.t_repro_missing", lang, n=n))
        vd = verdict.compute(run)
        bad_v = [v for v in vd if v["verdict"] == "input-error"]
        ok(not bad_v, t("check.verdict_ok", lang), t("check.verdict_bad", lang, why="; ".join(str(v["why"]) for v in bad_v)))

    if ok(bool(md), t("check.report_ok", lang), t("check.report_missing", lang)):
        for key, names in SECTIONS.items():
            if key == "install":
                continue
            ok(_heading(md, names) is not None, t("check.section_ok", lang, s=names[1]), t("check.section_missing", lang, s=" / ".join(names)))
        body = _section_body(md, SECTIONS["unverified"])
        ok(bool(re.search(r"^\s*[-*]\s+\S", body, re.M)), t("check.limits_ok", lang), t("check.limits_empty", lang))
        for v in vd:
            names = verdict_names(v["verdict"])
            ok(any(nm in md for nm in names), t("check.v_in_report_ok", lang, n=v["name"], v=names[1]),
               t("check.v_in_report_missing", lang, n=v["name"], v=" / ".join(names)))
        if any(v["kind"] == "code" and v["verdict"] != "discard" for v in vd):
            ok(_heading(md, SECTIONS["install"]) is not None, t("check.section_ok", lang, s=SECTIONS["install"][1]),
               t("check.section_missing", lang, s=" / ".join(SECTIONS["install"])))

    ok(in_index, t("check.index_ok", lang), t("check.index_missing", lang, run=run.name))
    return oks, fails
