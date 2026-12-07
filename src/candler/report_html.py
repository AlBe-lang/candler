"""report.md + evidence captures → report.html, written when `candler check` passes.

Everything in report.md and screen_text.md may quote the post, so all text is escaped,
nothing becomes a link, and a Content-Security-Policy allows only inline styles and the
run folder's own images. Images are referenced by relative path, so the page works as
long as it stays in the run folder.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from candler import runs, verdict
from candler.check import SECTIONS
from candler.i18n import t

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
CSP = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"

STYLE = """
:root{--bg:#f7f1ea;--card:rgba(255,255,255,.72);--line:rgba(60,40,20,.12);--ink:#1c1b22;--mute:#6b6470;
--amber:#e59a3c;--ok:#2f8f5b;--warn:#c27a12;--bad:#c2453a}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 15% -10%,#ffe3c2 0,transparent 60%),
radial-gradient(900px 500px at 110% 10%,#f6d0d8 0,transparent 55%),var(--bg);color:var(--ink);
font:15px/1.65 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Segoe UI","Noto Sans KR",sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 16px 64px;overflow-wrap:break-word}
section,header{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:clamp(14px,4vw,24px);min-width:0;
margin:0 0 18px;backdrop-filter:blur(14px);box-shadow:0 8px 30px rgba(80,50,20,.06)}
h1{font-size:26px;margin:0 0 10px;letter-spacing:-.02em}
h2{font-size:18px;margin:0 0 12px;letter-spacing:-.01em}
h2::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--amber);
margin-right:8px;vertical-align:middle}
h3{font-size:15px;margin:14px 0 6px}
ul{margin:0;padding-left:20px}li{margin:3px 0}
.tbl{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{min-width:3.2em;border-bottom:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:rgba(229,154,60,.1);font-weight:600}
code{background:rgba(28,27,34,.06);border-radius:5px;padding:1px 5px;font:13px ui-monospace,Menlo,monospace}
strong{color:#8a4b08}
.sev-CRITICAL,.sev-HIGH{color:var(--bad);font-weight:700}.sev-MEDIUM{color:var(--warn);font-weight:700}
.sev-LOW{color:var(--mute);font-weight:700}
figure{margin:0 0 16px}figure img{width:100%;height:auto;border-radius:12px;border:1px solid var(--line);background:#fff}
figcaption{color:var(--mute);font-size:13px;margin-top:4px}
.muted{color:var(--mute);font-size:13px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(280px,100%),1fr));gap:14px;margin:4px 0 12px}
.card{background:rgba(255,255,255,.8);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.card h3{margin:0 0 8px;font-size:15px;word-break:break-word}
.badge{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12.5px;font-weight:700;color:#fff;margin-right:6px}
.v-good{background:var(--ok)}.v-mid{background:var(--warn)}.v-bad{background:var(--bad)}.v-none{background:#8b8590}
.total{font-size:13px;color:var(--mute)}
.bar{display:grid;grid-template-columns:minmax(0,1fr) 92px 18px;align-items:center;gap:8px;font-size:13px;margin:5px 0}
.cells{display:grid;grid-template-columns:1fr 1fr;gap:3px}
.cells i{height:12px;border-radius:4px;background:rgba(28,27,34,.08)}
.s2 i{background:var(--ok)}.s1 i:first-child{background:var(--warn)}.s0 .cells i:first-child{box-shadow:inset 0 0 0 1.5px var(--bad)}
.s0 b{color:var(--bad)}
.answer{border:2px solid rgba(229,154,60,.45)}
.answer h1{font-size:24px}
.row{display:grid;grid-template-columns:minmax(0,1fr);gap:4px;padding:12px 0;border-bottom:1px solid var(--line)}
.row:last-of-type{border-bottom:0}
.row .name{font-weight:700;word-break:break-word}
.row .big{font-size:16px;font-weight:600}
.row .why{color:var(--mute);font-size:13px}
.big .badge{font-size:14px;padding:3px 12px}
.todo{background:rgba(194,122,18,.07);border-radius:10px;padding:8px 12px;margin-top:6px;font-size:13.5px}
.todo ol{margin:4px 0 0;padding-left:20px}
.disclaimer{border-left:4px solid var(--amber);background:rgba(229,154,60,.08);border-radius:10px;padding:10px 14px;
font-size:13px;color:#4a4450;margin:12px 0 0}
details{margin-top:6px}summary{cursor:pointer;color:var(--mute);font-size:13px}
"""


def _inline(s: str) -> str:
    s = html.escape(s, quote=True)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[(CRITICAL|HIGH|MEDIUM|LOW)\]", r'<span class="sev-\1">[\1]</span>', s)


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def md_to_html(md: str) -> tuple[str, str]:
    """A small Markdown subset (headings, lists, tables, paragraphs). Returns (title, body)."""
    title, out, para = "", [], []
    open_tag = ""
    lines = md.splitlines()
    i = 0

    def flush():
        if para:
            out.append(f"<p>{_inline(' '.join(para))}</p>")
            para.clear()

    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("# ") and not title:
            flush(); title = ln[2:].strip()
            out.append(f"<header><h1>{_inline(title)}</h1>"); open_tag = "header"
        elif re.match(r"^#{3,6} ", ln):
            flush(); out.append(f"<h3>{_inline(ln.lstrip('#').strip())}</h3>")
        elif ln.startswith("## "):
            flush()
            if open_tag:
                out.append(f"</{open_tag}>")
            out.append(f"<section><h2>{_inline(ln.lstrip('#').strip())}</h2>"); open_tag = "section"
        elif ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{3,}", lines[i + 1].strip()):
            flush()
            head = "".join(f"<th>{_inline(c)}</th>" for c in _cells(ln))
            rows, i = [], i + 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in _cells(lines[i])) + "</tr>")
                i += 1
            out.append(f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
            continue
        elif re.match(r"^\s*[-*] ", ln):
            flush(); items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                item = re.sub(r"^\s*[-*] ", "", lines[i])
                items.append(f"<li>{_inline(item)}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue
        elif not ln.strip() or ln.lstrip().startswith("<!--"):
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    if open_tag:
        out.append(f"</{open_tag}>")
    return title, "\n".join(out)


GOOD, BAD = {"install", "use", "accurate"}, {"discard", "inaccurate"}
MID = {"fix", "hold", "partly-inaccurate"}
SCORES_MARK = "@@CANDLER_SCORES@@"


def _score_cards(run: Path, lang: str) -> str:
    try:
        targets = runs.read_json(run / "findings.json").get("targets") or []
        verdicts = {v["name"]: v["verdict"] for v in verdict.compute(run)}
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    cards = []
    for tg in targets:
        sc = verdict.norm_scores(tg.get("scores"))
        if not sc:
            continue
        v = verdicts.get(tg.get("name"), "unknown")
        cls = _verdict_class(v)
        rows = []
        for k in verdict.SCORE_KEYS:
            n = sc.get(k)
            n = n if isinstance(n, int) and 0 <= n <= 2 else 0
            rows.append(f'<div class="bar s{n}"><span>{t("score." + k, lang)}</span>'
                        f'<span class="cells"><i></i><i></i></span><b>{n}</b></div>')
        total = sum(v_ for v_ in sc.values() if isinstance(v_, int))
        cards.append(f'<div class="card"><h3>{html.escape(str(tg.get("name") or ""))}</h3>'
                     f'<p><span class="badge {cls}">{html.escape(t("verdict." + v, lang))}</span>'
                     f'<span class="total">{total} / {2 * len(verdict.SCORE_KEYS)}</span></p>{"".join(rows)}</div>')
    if not cards:
        return ""
    return f'<p class="muted">{t("html.scores_legend", lang)}</p><div class="cards">{"".join(cards)}</div>'


def _verdict_class(v: str) -> str:
    return "v-good" if v in GOOD else "v-bad" if v in BAD else "v-mid" if v in MID else "v-none"


def _todo(why: list[str], lang: str) -> str:
    items = [t("todo." + w, lang) for w in why]
    items = [i for i, w in zip(items, why) if i != "todo." + w]  # only reasons that have an action
    if not items:
        return ""
    return (f'<div class="todo"><b>{t("html.todo", lang)}</b><ol>'
            + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ol></div>")


def _answer(run: Path, lang: str) -> str:
    """The conclusion first: one plain line per target, then a pointer to the evidence below."""
    try:
        computed = verdict.compute(run) if (run / "findings.json").exists() else []
    except (OSError, ValueError, KeyError, TypeError):
        computed = []
    rows = []
    for v in computed:
        key = v.get("verdict", "unknown")
        why = " · ".join(t(w, lang) for w in v.get("why") or [])
        rows.append(f'<div class="row"><span class="name">{html.escape(str(v.get("name") or ""))}</span>'
                    f'<span class="big"><span class="badge {_verdict_class(key)}">{html.escape(t("verdict." + key, lang))}</span>'
                    f'{html.escape(t("meaning." + key, lang))}</span>'
                    + (f'<span class="why">{t("html.reasons", lang)}: {html.escape(why)}</span>' if why else "")
                    + (_todo(v.get("why") or [], lang) if key in ("fix", "use") else "") + "</div>")
    head = f'<section class="answer"><h1>{t("html.answer", lang)}</h1>'
    if rows:
        crit = "".join(f"<li>{html.escape(c)}</li>" for c in t("html.criteria_body", lang).split("|"))
        head += ("".join(rows) + f'<details><summary>{t("html.criteria", lang)}</summary><ul>{crit}</ul></details>'
                 f'<p class="muted">{t("html.evidence_below", lang)}</p>')
    return head + f'<p class="disclaimer">{html.escape(t("html.disclaimer", lang))}</p></section>'


def _split_scores(md: str) -> tuple[str, str]:
    """Pull the Scores section's table out of the markdown so the page can show bars instead."""
    names = "|".join(re.escape(n) for n in SECTIONS["scores"])
    m = re.search(rf"^(##\s*(?:{names})\b[^\n]*\n)(.*?)(?=^##\s|\Z)", md, re.M | re.S)
    if not m:
        return md, ""
    return md[:m.end(1)] + SCORES_MARK + "\n\n" + md[m.end():], m.group(2)


def _evidence(run: Path, lang: str) -> str:
    imgs = [p for p in sorted((run / "frames").glob("*")) if p.suffix.lower() in IMAGE_EXT and p.is_file()]
    parts = []
    if imgs:
        figs = "".join(
            f'<figure><img src="{html.escape(p.relative_to(run).as_posix(), quote=True)}" alt="{html.escape(p.name)}" loading="lazy">'
            f"<figcaption>{html.escape(p.relative_to(run).as_posix())}</figcaption></figure>" for p in imgs)
        parts.append(f"<section><h2>{t('html.evidence', lang)}</h2>"
                     f'<p class="muted">{t("html.evidence_note", lang)}</p>{figs}</section>')
    st = run / "screen_text.md"
    if st.exists():
        text = re.sub(r"\A\s*# .*\n?", "", st.read_text(encoding="utf-8", errors="replace"))
        _, body = md_to_html(f"## {t('html.screen_text', lang)}\n" + re.sub(r"^## ", "### ", text, flags=re.M))
        parts.append(body)
    return "\n".join(parts)


def write(run: Path, lang: str = "en") -> Path | None:
    md = run / "report.md"
    if not md.exists():
        return None
    text, table_md = _split_scores(md.read_text(encoding="utf-8", errors="replace"))
    title, body = md_to_html(text)
    cards = _score_cards(run, lang)
    if cards:
        _, table = md_to_html(table_md)
        detail = f"<details><summary>{t('html.scores_table', lang)}</summary>{table}</details>" if table.strip() else ""
        body = body.replace(f"<p>{SCORES_MARK}</p>", cards + detail)
    else:
        body = body.replace(f"<p>{SCORES_MARK}</p>", md_to_html(table_md)[1])
    page = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
            f"<title>{html.escape(title or 'candler')}</title><style>{STYLE}</style></head>"
            f"<body><main>{_answer(run, lang)}\n{body}\n{_evidence(run, lang)}"
            f'<p class="disclaimer">{html.escape(t("html.disclaimer", lang))}</p></main></body></html>\n')
    out = run / "report.html"
    out.write_text(page, encoding="utf-8")
    return out
