"""`candler report <run>`: write the report skeleton with every required section for the agent to fill."""

from __future__ import annotations

from pathlib import Path

from candler import runs, verdict
from candler.check import NOT_APPLICABLE, SECTIONS
from candler.i18n import t


def skeleton(run: Path, lang: str = "en") -> str:
    i = 0 if lang == "ko" else 1
    st = runs.read_json(run / "state.json") if (run / "state.json").exists() else {}
    cl = runs.read_json(run / "claims.json") if (run / "claims.json").exists() else {}
    url = st.get("url", "")
    if cl.get("not_applicable"):
        return (f"# {NOT_APPLICABLE[i]}\n- {t('report.source', lang)}: {url}\n"
                f"- {t('report.verdict', lang)}: **{NOT_APPLICABLE[i]}**\n- {t('report.reason', lang)}: {cl['not_applicable']}\n\n"
                f"## {SECTIONS['unverified'][i]}\n- \n")
    lines = [f"# {t('report.title', lang)}", f"- {t('report.source', lang)}: {url}"]
    if (run / "ads.json").exists():
        ads = runs.read_json(run / "ads.json")
        lines.append(f"- {t('report.ads', lang)}: {', '.join(ads.get('summary') or []) or t('report.ads_none', lang)}")
    if (run / "findings.json").exists():
        for v in verdict.compute(run):
            why = ", ".join(t(w, lang) for w in v["why"])
            lines.append(f"- {t('report.verdict', lang)}: {v['name']} → **{t('verdict.' + v['verdict'], lang)}** ({why})")
    else:
        lines.append(f"- {t('report.verdict', lang)}: {t('report.todo_verdict', lang)}")
    lines.append(f"- {t('report.summary', lang)}: ")
    for key in ("claims", "scores", "findings", "where", "install"):
        lines += ["", f"## {SECTIONS[key][i]}", ""]
    lines += ["", f"## {t('report.ideas', lang)}", "", "", f"## {SECTIONS['unverified'][i]}", "- ", ""]
    return "\n".join(lines)


def write(run: Path, lang: str = "en", overwrite: bool = False) -> Path:
    p = run / "report.md"
    if p.exists() and not overwrite:
        raise FileExistsError(p)
    p.write_text(skeleton(run, lang), encoding="utf-8")
    return p
