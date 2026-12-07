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
:root{--app:#f3f6fd;--main:#1f1c2e;--second:#4a4a4a;--hover:#c3cff4;--panel:#fff;--box-border:#e9ebf0;--box-hover:#fafcff;
--good:#34c471;--good-bg:#c8f7dc;--mid:#ff942e;--mid-bg:#fee4cb;--bad:#df3670;--bad-bg:#ffd3e2;--none:#4f3ff0;--none-bg:#e9e7fd;
--chart:#4067f9;--ease:cubic-bezier(.19,1,.56,1);--out:cubic-bezier(.23,1,.32,1)}
*{box-sizing:border-box}
html,body{width:100%;height:100vh;margin:0}
body{font-family:"DM Sans",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Segoe UI","Noto Sans KR",sans-serif;
overflow:hidden;display:flex;justify-content:center;background:var(--app);color:var(--main);font-size:14px;line-height:1.55;
font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
a{color:inherit}
.app-container{width:100%;max-width:1800px;height:100%;display:flex;flex-direction:column}
/* header */
.app-header{display:flex;justify-content:space-between;align-items:center;width:100%;padding:16px 24px;gap:16px}
.app-header-left{display:flex;align-items:center;flex-grow:1;min-width:0;padding-left:4px}
.app-name{display:flex;align-items:center;gap:8px;margin:0 32px 0 0;font-size:20px;line-height:24px;font-weight:700;flex:none;text-decoration:none;letter-spacing:-.03em}
.search-wrapper{border-radius:20px;background:#fff;height:40px;display:flex;align-items:center;gap:10px;width:100%;max-width:480px;
padding:0 20px;box-shadow:0 2px 6px 0 rgba(136,148,171,.2),0 24px 20px -24px rgba(71,82,107,.1);overflow:hidden;color:var(--second)}
.search-wrapper span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:14px}
.search-wrapper svg{flex:none;opacity:.6}
.profile-btn{display:flex;align-items:center;gap:8px;padding-left:12px;border-left:2px solid #ddd;flex:none}
.profile-btn img{width:32px;height:32px;object-fit:cover;border-radius:50%}
.profile-btn span{font-size:16px;font-weight:700}
/* content */
.app-content{display:flex;height:100%;overflow:hidden;padding:16px 24px 24px 0;min-height:0}
.app-sidebar{width:236px;flex:none;padding:8px 12px 24px 16px;overflow-y:auto;display:flex;flex-direction:column;gap:4px}
.side-label{font-size:12px;font-weight:700;color:var(--second);opacity:.6;margin:18px 12px 6px}
.side-label:first-child{margin-top:0}
.app-sidebar-link{display:flex;align-items:center;gap:10px;padding:10px 14px;border-radius:20px;text-decoration:none;
font-size:14px;font-weight:500;color:var(--main);transition:background-color .2s ease,color .2s ease}
.app-sidebar-link span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.app-sidebar-link:hover{background:var(--hover);color:#fff}
.app-sidebar-link i{width:8px;height:8px;border-radius:50%;flex:none}
.app-sidebar-link:active{transform:scale(.98)}
.i-good{background:var(--good)}.i-mid{background:var(--mid)}.i-bad{background:var(--bad)}.i-none{background:var(--none)}.i-plain{background:var(--hover)}
/* main panel */
.projects-section{flex:2;min-width:0;background:var(--panel);border-radius:32px;padding:32px 32px 0;overflow:hidden;height:100%;display:flex;flex-direction:column}
.views{overflow-y:auto;flex:1;margin:0 -32px;padding:0 32px 32px;scroll-behavior:smooth}
.view{display:none;animation:rise .45s var(--out) both}
.view:target,.views:not(:has(.view:target)) #overview{display:block}
.projects-section-header{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:24px}
.projects-section-header h2,.projects-section-header p{font-size:24px;line-height:32px;font-weight:700;opacity:.9;margin:0}
.projects-section-header .time{font-size:16px;font-weight:500;opacity:.6;white-space:nowrap}
.projects-section-line{display:flex;justify-content:space-between;align-items:center;padding-bottom:32px;gap:16px;flex-wrap:wrap}
.projects-status{display:flex;flex-wrap:wrap;row-gap:8px}
.item-status{display:flex;flex-direction:column;margin-right:16px}
.item-status:not(:last-child) .status-type::after{content:"";position:absolute;right:8px;top:50%;transform:translateY(-50%);
width:6px;height:6px;border-radius:50%;border:1px solid var(--second)}
.status-number{font-size:24px;line-height:32px;font-weight:700}
.item-status{padding:10px 16px 10px 14px;border-radius:16px;margin-right:10px!important}
.item-status .status-type{padding-right:0!important;display:flex;align-items:center;gap:6px;font-weight:500}
.item-status .status-type::after{display:none!important}
.item-status .status-type::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor}
.st-all{background:#f3f6fd}.st-all .status-type::before{display:none}
.st-good{background:var(--good-bg)}.st-good .status-number,.st-good .status-type{color:#1c7a45}
.st-mid{background:var(--mid-bg)}.st-mid .status-number,.st-mid .status-type{color:#a3520a}
.st-bad{background:var(--bad-bg)}.st-bad .status-number,.st-bad .status-type{color:#a51e4e}
.status-type{position:relative;padding-right:24px;color:var(--second)}
.finding{margin:0;color:var(--second);max-width:52ch}
.project-boxes{display:flex;flex-wrap:wrap;margin:0 -8px}
.project-box-wrapper{width:33.3%;padding:8px}
.project-box{display:block;height:100%;border-radius:30px;padding:16px;text-decoration:none;color:var(--main);
transition:transform .2s var(--out),box-shadow .2s ease;animation:rise .5s var(--out) both}
.project-box:hover{transform:translateY(-2px);box-shadow:0 10px 24px -12px rgba(71,82,107,.35)}
.project-box:active{transform:scale(.98)}
.b-good{background:var(--good-bg);--c:var(--good)}.b-mid{background:var(--mid-bg);--c:var(--mid)}
.b-bad{background:var(--bad-bg);--c:var(--bad)}.b-none{background:var(--none-bg);--c:var(--none)}
.project-box-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px}
.project-box-header span{color:#4a4a4a;opacity:.7;font-size:14px;line-height:16px}
.project-box-content-header{text-align:center;margin-bottom:16px}
.project-box-content-header p{margin:0}
.box-content-header{font-size:16px;line-height:24px;font-weight:700;opacity:.7;word-break:break-word}
.box-content-subheader{font-size:13.5px;line-height:20px;opacity:.7;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.box-progress-header{font-size:14px;font-weight:700;line-height:16px;margin:0}
.box-progress-bar{width:100%;height:4px;border-radius:6px;overflow:hidden;background:#fff;margin:8px 0}
.box-progress{display:block;height:4px;border-radius:6px;background:var(--c);transform-origin:left;animation:grow .9s var(--out) both}
.box-progress-percentage{text-align:right;margin:0;font-size:14px;font-weight:700;line-height:16px}
.project-box-footer{display:flex;justify-content:space-between;align-items:center;gap:8px;padding-top:16px;margin-top:16px;position:relative}
.project-box-footer::after{content:"";position:absolute;background:rgba(255,255,255,.6);width:calc(100% + 32px);top:0;left:-16px;height:1px}
.fails-n{font-size:12.5px;opacity:.75}
.days-left{background:rgba(255,255,255,.6);font-size:12px;border-radius:20px;padding:6px 16px;font-weight:700;color:var(--c);flex:none}
.criteria{margin:20px 0 0}
.foot-note{margin:32px 0 0;padding-top:16px;border-top:1px solid var(--box-border);font-size:12px;color:var(--second);opacity:.75}
.views:not(:has(.view:target)) .foot-note{display:none}
/* messages panel */
.messages-section{flex:1;min-width:280px;max-width:400px;margin-left:24px;background:var(--panel);border-radius:30px;overflow:auto;padding-bottom:24px}
.messages-section .projects-section-header{position:sticky;top:0;z-index:1;padding:32px 24px 0;background:var(--panel);margin-bottom:16px}
.messages-section .projects-section-header p{font-size:20px}
.post{padding:0 24px 16px;display:flex;gap:14px}
.post img{width:72px;height:90px;object-fit:cover;border-radius:16px;flex:none}
.post p{margin:0;font-size:13px;color:var(--second);word-break:break-all}
.message-box{border-top:1px solid var(--box-border);padding:16px;display:flex;align-items:flex-start;width:100%;text-decoration:none;
transition:background-color .2s ease}
.message-box:hover{background:var(--box-hover);border-top-color:var(--hover)}
.message-box:hover+.message-box{border-top-color:var(--hover)}
.message-box.now{background:#f6f8fe}
.avatar{font-size:12.5px!important}
.avatar{width:40px;height:40px;border-radius:50%;flex:none;display:flex;align-items:center;justify-content:center;font-weight:700;
color:#fff;font-size:15px}
.a-good{background:var(--good)}.a-mid{background:var(--mid)}.a-bad{background:var(--bad)}.a-none{background:var(--none)}
.message-content{padding-left:16px;width:100%;min-width:0}
.message-header{display:flex;align-items:center;justify-content:space-between;gap:8px}
.message-header .name{font-size:15px;line-height:22px;font-weight:700;word-break:break-word;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.message-line{font-size:13.5px;line-height:20px;margin:6px 0;color:var(--second);opacity:.8}
.message-line.time{text-align:right;margin-bottom:0;font-weight:700;opacity:1}
.t-good{color:var(--good)}.t-mid{color:var(--mid)}.t-bad{color:var(--bad)}.t-none{color:var(--none)}
.notice-main{margin:20px 0 0!important}
.notice{margin:8px 24px 0;padding:14px 16px;border-radius:20px;background:#f6f8fe;font-size:12.5px;line-height:1.6;color:var(--second)}
/* detail views */
.badge{display:inline-block;border-radius:20px;padding:4px 12px;font-size:12px;font-weight:700;white-space:nowrap;background:rgba(255,255,255,.6)}
.v-good{background:var(--good-bg);color:#1c7a45}.v-mid{background:var(--mid-bg);color:#a3520a}.v-bad{background:var(--bad-bg);color:#a51e4e}
.v-none{background:var(--none-bg);color:#3b2fc4}
.view h3{font-size:17px;font-weight:700;margin:28px 0 12px}
.view h4{font-size:13px;font-weight:700;margin:0 0 8px;opacity:.6}
.kv2{display:grid;grid-template-columns:110px minmax(0,1fr);gap:10px 20px;margin:0}
.kv2 dt{color:var(--second);opacity:.7}.kv2 dd{margin:0}
.vs{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.vs>div{border-radius:30px;padding:20px}
.said{background:var(--none-bg)}.found{background:#dbf6fd}
.said>div+div{margin-top:14px;padding-top:14px;border-top:1px solid rgba(255,255,255,.7)}
.vs q{display:block;margin:6px 0;font-weight:500}
.vs small{display:block;color:var(--second);opacity:.8;font-size:12.5px;margin-top:4px}
.found p{margin:8px 0}
.safety,.flist{list-style:none;padding:0;margin:0}
.safety li,.flist li{display:grid;gap:12px;padding:14px 0;border-top:1px solid var(--box-border)}
.safety li{grid-template-columns:minmax(0,1fr) auto;align-items:start}
.safety small{display:block;color:var(--second);opacity:.7;font-size:12.5px}.safety p{margin:4px 0 0}
.flist li{grid-template-columns:84px minmax(0,1fr)}.flist small{display:block;margin-top:3px}
.sev{align-self:start;font-size:11px;font-weight:700;text-align:center;border-radius:20px;padding:4px 0;background:var(--none-bg);color:#3b2fc4}
.sev.sev-CRITICAL,.sev.sev-HIGH{background:var(--bad-bg);color:#a51e4e}.sev.sev-MEDIUM{background:var(--mid-bg);color:#a3520a}
.sev-CRITICAL,.sev-HIGH{color:var(--bad);font-weight:700}.sev-MEDIUM{color:var(--mid);font-weight:700}.sev-LOW{opacity:.7;font-weight:700}
.big{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 8px;font-size:15px;font-weight:500}
.fails{list-style:none;margin:6px 0 0;padding:0;font-size:13.5px}
.fails li{display:flex;gap:8px;align-items:baseline}
.fails li::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--bad);flex:none;transform:translateY(-2px)}
.todo{margin-top:14px;padding:18px 20px;border-radius:30px;background:var(--mid-bg)}
.todo b{font-weight:700}.todo ol{margin:8px 0 0;padding-left:20px}
.sech{margin:18px 0 6px!important;opacity:1!important;font-size:14px!important}
.muted{color:var(--second);opacity:.7;font-size:12.5px}
p{margin:8px 0}ul,ol{margin:0;padding-left:20px}li{margin:3px 0}
.tbl{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th{text-align:left;font-weight:700;padding:10px;border-bottom:1px solid var(--box-border);white-space:nowrap;opacity:.7}
td{padding:10px;border-bottom:1px solid var(--box-border);vertical-align:top;min-width:3.2em}
code{font:12.5px ui-monospace,Menlo,monospace;background:#f3f6fd;border-radius:6px;padding:1px 6px}
strong{font-weight:700}
details{margin-top:12px}summary{cursor:pointer;font-size:13px;font-weight:500;opacity:.7;width:max-content;transition:opacity .2s ease}
summary:hover{opacity:1}
.panel{padding:0;margin:0 0 32px;min-width:0;overflow-wrap:break-word}
.panel h2{font-size:18px;font-weight:700;margin:0 0 12px}
.panel h3{font-size:15px}
/* scores */
.cards{display:flex;flex-wrap:wrap;margin:8px -8px 0}
.card{width:calc(50% - 16px);margin:8px;border-radius:30px;padding:20px;background:#f3f6fd}
.card h3{margin:0 0 8px;font-size:15px;word-break:break-word}
.total{font-size:12.5px;opacity:.7;margin-left:8px}
.cols{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;align-items:end;margin-top:16px}
.col{position:relative;display:flex;flex-direction:column;align-items:center;gap:4px;outline:none}
.well{width:100%;max-width:30px;height:96px;display:flex;align-items:flex-end;background:#fff;border-radius:10px;overflow:hidden}
.well i{display:block;width:100%;background:var(--chart);border-radius:10px;transform-origin:bottom;animation:climb .8s var(--out) both;
transition:opacity .15s ease}
.s1 .well i{background:var(--mid)}.s0 .well i{background:var(--bad);height:6px!important}
.col b{font-size:13px}.s0 b{color:var(--bad)}
.col em{font-style:normal;font-size:11.5px;opacity:.7;white-space:nowrap}
.col:hover .well i,.col:focus-visible .well i{opacity:.75}
.tip{position:absolute;bottom:calc(100% + 6px);left:50%;width:max-content;max-width:220px;background:var(--main);color:#fff;
font-size:12px;line-height:1.45;padding:8px 12px;border-radius:14px;opacity:0;pointer-events:none;
transform:translate(-50%,4px) scale(.97);transform-origin:bottom center;transition:opacity .15s ease,transform .15s var(--out);z-index:3}
.col:hover .tip,.col:focus-visible .tip{opacity:1;transform:translate(-50%,0) scale(1)}
.col:first-child .tip{left:0;transform:translate(0,4px) scale(.97);transform-origin:bottom left}
.col:first-child:hover .tip,.col:first-child:focus-visible .tip{transform:none}
.col:last-child .tip{left:auto;right:0;transform:translate(0,4px) scale(.97);transform-origin:bottom right}
.col:last-child:hover .tip,.col:last-child:focus-visible .tip{transform:none}
figure{margin:0 0 16px}figure img{width:100%;height:auto;border-radius:20px;background:#f3f6fd}
figcaption{opacity:.7;font-size:12px;margin-top:4px}
/* motion */
@keyframes rise{from{opacity:0;transform:translateY(10px)}}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes climb{from{transform:scaleY(0)}}
.project-box-wrapper:nth-child(2) .project-box{animation-delay:.05s}.project-box-wrapper:nth-child(3) .project-box{animation-delay:.1s}
.project-box-wrapper:nth-child(4) .project-box{animation-delay:.15s}.project-box-wrapper:nth-child(5) .project-box{animation-delay:.2s}
.project-box-wrapper:nth-child(6) .project-box{animation-delay:.25s}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.views{scroll-behavior:auto}}
/* responsive */
@media (max-width:1180px){.project-box-wrapper{width:50%}}
@media (max-width:980px){.messages-section{display:none}.card{width:calc(100% - 16px)}}
@media (max-width:720px){.app-name{margin:0 16px}.profile-btn span{display:none}.search-wrapper{display:none}
.vs{grid-template-columns:1fr}.kv2{grid-template-columns:1fr}.kv2 dt{margin-top:6px}}
@media (max-width:640px){body{overflow:auto;height:auto}html{height:auto}.app-container{height:auto}
.app-content{flex-direction:column;padding:0 12px 24px;overflow:visible}
.app-sidebar{width:auto;flex-direction:row;overflow-x:auto;padding:0 0 12px;gap:6px;scrollbar-width:none}
.app-sidebar::-webkit-scrollbar{display:none}.side-label{display:none}
.app-sidebar-link{flex:none;background:#fff;padding:8px 14px}
.projects-section{border-radius:24px;padding:24px 16px 0;height:auto;overflow:visible}
.views{overflow:visible;margin:0 -16px;padding:0 16px 24px}
.project-box-wrapper{width:100%}.projects-section-header h2,.projects-section-header p{font-size:19px}
.messages-section{display:block;margin:16px 0 0;max-width:none;overflow:visible}}
"""


def _inline(s: str) -> str:
    s = html.escape(s, quote=True)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[(CRITICAL|HIGH|MEDIUM|LOW)\]", r'<span class="sev-\1">[\1]</span>', s)


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def md_to_html(md: str, prefix: str = "s") -> tuple[str, str, list[tuple[str, str]]]:
    """A small Markdown subset (headings, lists, tables, paragraphs).

    Returns (title, body, toc). Each `##` section becomes a panel with an id; toc lists (id, heading).
    The `#` title block becomes the first panel; its heading is returned as the title.
    """
    title, out, para, toc = "", [], [], []
    open_tag = False
    lines = md.splitlines()
    i = 0

    def flush():
        if para:
            out.append(f"<p>{_inline(' '.join(para))}</p>")
            para.clear()

    def panel(heading: str, extra: str = "") -> str:
        sid = f"{prefix}{len(toc) + 1}"
        toc.append((sid, heading))
        return f'<section class="panel{extra}" id="{sid}"><h2>{_inline(heading)}</h2>'

    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("# ") and not title:
            flush(); title = ln[2:].strip()
            out.append(panel(SUMMARY_MARK)); open_tag = True
        elif re.match(r"^#{3,6} ", ln):
            flush(); out.append(f"<h3>{_inline(ln.lstrip('#').strip())}</h3>")
        elif ln.startswith("## "):
            flush()
            if open_tag:
                out.append("</section>")
            out.append(panel(ln.lstrip("#").strip())); open_tag = True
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
        out.append("</section>")
    return title, "\n".join(out), toc


GOOD, BAD = {"install", "use", "accurate"}, {"discard", "inaccurate"}
MID = {"fix", "hold", "partly-inaccurate"}
SCORES_MARK = "@@CANDLER_SCORES@@"
SUMMARY_MARK = "@@CANDLER_SUMMARY@@"
GAUGE_C = 339.29  # 2πr for r = 54

def _tone(v: str) -> str:
    return "good" if v in GOOD else "bad" if v in BAD else "mid" if v in MID else "none"


def _verdict_class(v: str) -> str:
    return "v-" + _tone(v)


def _computed(run: Path) -> list[dict]:
    try:
        return verdict.compute(run) if (run / "findings.json").exists() else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _targets(run: Path) -> list[dict]:
    try:
        return runs.read_json(run / "findings.json").get("targets") or []
    except (OSError, ValueError, AttributeError):
        return []


def _total(tg: dict) -> int | None:
    sc = verdict.norm_scores(tg.get("scores"))
    vals = [sc.get(k) for k in verdict.SCORE_KEYS]
    if not any(isinstance(v, int) for v in vals):
        return None
    return sum(v for v in vals if isinstance(v, int) and 0 <= v <= 2)


def _score_cards(run: Path, lang: str) -> str:
    verdicts = {v["name"]: v["verdict"] for v in _computed(run)}
    cards = []
    for tg in _targets(run):
        sc = verdict.norm_scores(tg.get("scores"))
        if not sc:
            continue
        v = verdicts.get(tg.get("name"), "unknown")
        cols = []
        for j, k in enumerate(verdict.SCORE_KEYS):
            n = sc.get(k)
            n = n if isinstance(n, int) and 0 <= n <= 2 else 0
            tip = f'{t("score." + k, lang)} {n}: {t(f"rubric.{k}.{n}", lang)}'
            cols.append(f'<div class="col s{n}" tabindex="0"><div class="well"><i style="height:{(n / 2) * 100 if n else 6:.0f}%;'
                        f'animation-delay:{j * .08:.2f}s"></i></div><b>{n}</b><em>{t("short." + k, lang)}</em>'
                        f'<span class="tip">{html.escape(tip)}</span></div>')
        cards.append(f'<div class="card"><h3>{html.escape(str(tg.get("name") or ""))}</h3>'
                     f'<p><span class="badge {_verdict_class(v)}">{html.escape(t("verdict." + v, lang))}</span>'
                     f'<span class="total">{t("html.ref_score", lang)} {_total(tg) or 0} / {2 * len(verdict.SCORE_KEYS)}</span></p>'
                     f'<div class="cols">{"".join(cols)}</div></div>')
    if not cards:
        return ""
    head = "".join(f"<th>{n}</th>" for n in (2, 1, 0))
    rows = "".join(f'<tr><td>{t("score." + k, lang)}</td>'
                   + "".join(f"<td>{html.escape(t(f'rubric.{k}.{n}', lang))}</td>" for n in (2, 1, 0)) + "</tr>"
                   for k in verdict.SCORE_KEYS)
    rubric = (f'<details><summary>{t("html.rubric", lang)}</summary><div class="tbl"><table><thead><tr><th></th>{head}'
              f"</tr></thead><tbody>{rows}</tbody></table></div></details>")
    return f'<p class="muted">{t("html.scores_legend", lang)}</p><div class="cards">{"".join(cards)}</div>{rubric}'


def _todo_items(why: list[str], lang: str) -> list[str]:
    return [t("todo." + w, lang) for w in why if t("todo." + w, lang) != "todo." + w]


def _todo(why: list[str], lang: str) -> str:
    items = _todo_items(why, lang)
    if not items:
        return ""
    return (f'<div class="todo"><b>{t("html.todo", lang)}</b><ol>'
            + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ol></div>")


def _gauge(pct: float, tone: str, label: str, sub: str) -> str:
    off = GAUGE_C * (1 - max(0.0, min(1.0, pct)))
    return (f'<div class="gauge"><svg viewBox="0 0 120 120" aria-hidden="true">'
            f'<circle class="trk" cx="60" cy="60" r="54" fill="none" stroke-width="7"/>'
            f'<circle class="bar c-{tone}" cx="60" cy="60" r="54" fill="none" stroke-width="7" '
            f'stroke-dasharray="{GAUGE_C}" stroke-dashoffset="{off:.2f}"/></svg>'
            f"<b>{html.escape(label)}<small>{html.escape(sub)}</small></b></div>")


def _target_of(run: Path, name) -> dict:
    return next((tg for tg in _targets(run) if tg.get("name") == name), {})


def _failed(tg: dict, lang: str) -> list[str]:
    sec = tg.get("security") or {}
    out = []
    for k, passed in verdict.checks(tg):
        if passed:
            continue
        if k.startswith("rule.sec."):
            q = k.split(".", 2)[2]
            out.append(f'{t("secq." + q, lang)}: {t("secstat." + str(sec.get(q, "unknown")), lang)}')
        else:
            out.append(t("fail." + k, lang))
    return out


SEC_TONE = {"safe": "good", "caution": "mid", "danger": "bad", "unknown": "none"}


def _safety(tg: dict, lang: str) -> str:
    sec = tg.get("security") or {}
    if not any(k in sec for k in verdict.SECURITY_KEYS):
        return ""
    notes = sec.get("notes") or {}
    rows = []
    for k in verdict.SECURITY_KEYS:
        st = sec.get(k) if sec.get(k) in SEC_TONE else "unknown"
        rows.append(f'<li><div><b>{t("secq." + k, lang)}</b><small>{t("secd." + k, lang)}</small>'
                    + (f"<p>{_inline(str(notes[k]))}</p>" if notes.get(k) else "")
                    + f'</div><span class="badge v-{SEC_TONE[st]}">{t("secstat." + st, lang)}</span></li>')
    return (f'<h4 class="sech">{t("html.sec_check", lang)}</h4><p class="muted">{t("html.sec_note", lang)}</p>'
            f'<ul class="safety">{"".join(rows)}</ul>')


def _ctype(run: Path, tg: dict, lang: str) -> str:
    try:
        claims = {c.get("id"): c for c in runs.read_json(run / "claims.json").get("claims") or []}
    except (OSError, ValueError, AttributeError):
        claims = {}
    for cid in tg.get("claim_ids") or []:
        ty = (claims.get(cid) or {}).get("type")
        if ty:
            return t("ctype." + ty, lang)
    return t("ctype.technique", lang)


def _answer(run: Path, lang: str) -> str:
    """Overview: one box per target (rules passed as a progress bar, verdict, failed count); each opens its detail."""
    computed = _computed(run)
    tones = [_tone(v.get("verdict", "unknown")) for v in computed]
    boxes = []
    for i, v in enumerate(computed, 1):
        key, name = v.get("verdict", "unknown"), str(v.get("name") or "")
        tg = _target_of(run, v.get("name"))
        rules = verdict.checks(tg)
        ok = sum(1 for _, passed in rules if passed)
        pct = round(100 * ok / len(rules)) if rules else 0
        nfail = len(rules) - ok
        boxes.append(
            f'<div class="project-box-wrapper"><a class="project-box b-{_tone(key)}" href="#t{i}">'
            f'<div class="project-box-header"><span>{_esc(_ctype(run, tg, lang))}</span></div>'
            f'<div class="project-box-content-header"><p class="box-content-header">{_esc(name)}</p>'
            f'<p class="box-content-subheader">{_esc((tg.get("about") or {}).get("use_for") or t("meaning." + key, lang))}</p></div>'
            f'<p class="box-progress-header">{t("html.rules_passed", lang)} {ok}/{len(rules)}</p>'
            f'<div class="box-progress-bar"><span class="box-progress" style="width:{pct}%;animation-delay:{.15 + i * .06:.2f}s"></span></div>'
            f'<p class="box-progress-percentage">{pct}%</p>'
            f'<div class="project-box-footer"><span class="fails-n">'
            f'{t("html.failed_n", lang, n=nfail) if nfail else t("html.no_issue", lang)}</span>'
            f'<span class="days-left">{_esc(t("verdict." + key, lang))}</span></div></a></div>')
    status = "".join(
        f'<div class="item-status st-{tone}"><span class="status-number">{n}</span><span class="status-type">{t(k, lang)}</span></div>'
        for k, n, tone in (("html.stat_targets", len(tones), "all"), ("html.stat_ok", tones.count("good"), "good"),
                           ("html.stat_cond", tones.count("mid"), "mid"),
                           ("html.stat_stop", tones.count("bad") + tones.count("none"), "bad")))
    finding = t("html.finding", lang, n=len(tones), ok=tones.count("good"), cond=tones.count("mid"),
                stop=tones.count("bad") + tones.count("none")) if tones else ""
    crit = "".join(f"<li>{html.escape(c)}</li>" for c in t("html.criteria_body", lang).split("|"))
    return (f'<section class="view" id="overview"><div class="projects-section-header"><h2>{t("html.answer", lang)}</h2></div>'
            f'<div class="projects-section-line"><div class="projects-status">{status}</div><p class="finding">{_esc(finding)}</p></div>'
            f'<div class="project-boxes">{"".join(boxes)}</div>'
            f'<p class="muted">{t("html.rules_note", lang)} {t("html.click_detail", lang)}</p>'
            f'<details class="criteria"><summary>{t("html.criteria", lang)}</summary><ul>{crit}</ul></details>'
            f'<p class="notice notice-main">{_esc(t("html.disclaimer", lang))}</p></section>')


def _esc(x) -> str:
    return html.escape(str(x or ""))


def _details(run: Path, lang: str) -> tuple[str, list[tuple[str, str, str]]]:
    """One section per target: what it is → post vs. findings → security → can I use it."""
    claims = {}
    if (run / "claims.json").exists():
        try:
            claims = {c.get("id"): c for c in runs.read_json(run / "claims.json").get("claims") or []}
        except (OSError, ValueError, AttributeError):
            claims = {}
    parts, nav = [], []
    for i, v in enumerate(_computed(run), 1):
        tg = _target_of(run, v.get("name"))
        key, name = v.get("verdict", "unknown"), str(v.get("name") or "")
        about = tg.get("about") or {}
        feats = "".join(f"<li>{_inline(str(f))}</li>" for f in about.get("features") or [])
        rows = [(t("html.what", lang), about.get("what")), (t("html.use_for", lang), about.get("use_for")),
                (t("html.role", lang), about.get("role"))]
        kv = "".join(f"<dt>{k}</dt><dd>{_inline(str(val))}</dd>" for k, val in rows if val)
        if feats:
            kv += f"<dt>{t('html.features', lang)}</dt><dd><ul>{feats}</ul></dd>"
        what = f'<dl class="kv2">{kv}</dl>' if kv else f'<p class="muted">{t("html.no_about", lang)}</p>'
        said = []
        for cid in tg.get("claim_ids") or []:
            c = claims.get(cid) or {}
            if not c:
                continue
            lines = [f"<b>{_esc(c.get('name'))}</b>"]
            if c.get("said"):
                lines.append(f"<q>{_inline(c['said'])}</q>")
            if c.get("install"):
                lines.append(f"<small>{t('html.install_in_post', lang)}: {_inline(c['install'])}</small>")
            if c.get("evidence"):
                lines.append(f"<small>{t('html.seen_at', lang)}: {_inline(c['evidence'])}</small>")
            said.append("<div>" + "<br>".join(lines) + "</div>")
        ex = verdict.norm_existence(tg.get("existence")) or "unmeasured"
        found = [f'<span class="badge {_verdict_class("accurate" if ex == "confirmed" else "fix" if ex == "partial" else "unknown" if ex == "unmeasured" else "discard")}">'
                 f'{_esc(t("existence." + ex, lang))}</span>']
        if tg.get("verified"):
            found.append(f"<p>{_inline(tg['verified'])}</p>")
        notes = [c.get("note") for cid in tg.get("claim_ids") or [] if (c := claims.get(cid)) and c.get("note")]
        found += [f"<p>{_inline(n)}</p>" for n in notes]
        if tg.get("install_analysis"):
            found.append(f"<details><summary>{t('html.install_analysis', lang)}</summary><p>{_inline(tg['install_analysis'])}</p></details>")
        if tg.get("read"):
            found.append(f"<small>{t('html.read_files', lang)}: {_esc(', '.join(map(str, tg['read'])))}</small>")
        real = [f for f in tg.get("findings") or [] if f.get("real")]
        benign = [f for f in tg.get("findings") or [] if not f.get("real")]
        order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        real.sort(key=lambda f: order.get(f.get("severity"), 9))

        def flist(fs):
            return "<ul class=\"flist\">" + "".join(
                f'<li><span class="sev sev-{_esc(f.get("severity"))}">{_esc(f.get("severity"))}</span>'
                f'<div>{_inline(str(f.get("desc") or ""))}' + (f'<small><code>{_esc(f.get("where"))}</code></small>' if f.get("where") else "")
                + "</div></li>" for f in fs) + "</ul>"
        sec = _safety(tg, lang) + f'<h4 class="sech">{t("html.sec_findings", lang)}</h4>'
        sec += flist(real) if real else f'<p class="muted">{t("html.no_real", lang)}</p>'
        if benign:
            sec += f"<details><summary>{t('html.false_alarms', lang, n=len(benign))}</summary>{flist(benign)}</details>"
        failed = _failed(tg, lang)
        use = (f'<p class="big"><span class="badge {_verdict_class(key)}">{_esc(t("verdict." + key, lang))}</span>'
               f'{_esc(t("meaning." + key, lang))}</p>'
               + ("<ul class=\"fails\">" + "".join(f"<li>{_esc(x)}</li>" for x in failed) + "</ul>" if failed else "")
               + (_todo(v.get("why") or [], lang) if key in ("fix", "use") else ""))
        parts.append(
            f'<section class="view tgt" id="t{i}"><div class="projects-section-header"><h2>{_esc(name)}</h2>'
            f'<span class="badge {_verdict_class(key)}">{_esc(t("verdict." + key, lang))}</span></div>'
            f'<h3>{t("html.detail_what", lang)}</h3>{what}'
            f'<h3>{t("html.claim_vs", lang)}</h3><div class="vs"><div class="said"><h4>{t("html.post_said", lang)}</h4>'
            + ("".join(said) or '<p class="muted">–</p>')
            + f'</div><div class="found"><h4>{t("html.we_found", lang)}</h4>{"".join(found)}</div></div>'
            f'<h3>{t("html.security", lang)}</h3>{sec}'
            f'<h3>{t("html.can_use", lang)}</h3>{use}</section>')
        nav.append((f"t{i}", name, _tone(key)))
    return "\n".join(parts), nav


def _thumb(run: Path) -> str:
    for pat in ("media/post_thumb.*", "media/01_thumb.*", "frames/sheet_01.*"):
        for p in sorted(run.glob(pat)):
            if p.suffix.lower() in IMAGE_EXT:
                return html.escape(p.relative_to(run).as_posix(), quote=True)
    return ""


def _post_info(run: Path) -> tuple[str, str]:
    """(post URL, uploader) for the header."""
    st = runs.read_json(run / "state.json") if (run / "state.json").exists() else {}
    meta = runs.read_json(run / "meta.json") if (run / "meta.json").exists() else {}
    return str(st.get("url") or meta.get("webpage_url") or ""), str(meta.get("channel") or meta.get("uploader") or "")


LOGO = ('<svg width="36" height="36" viewBox="8 4 48 54" aria-hidden="true"><defs><radialGradient id="cg" cx="50%" cy="85%" r="65%">'
        '<stop offset="0%" stop-color="#F5B041" stop-opacity=".9"/><stop offset="65%" stop-color="#E59A3C" stop-opacity=".25"/>'
        '<stop offset="100%" stop-color="#E59A3C" stop-opacity="0"/></radialGradient></defs>'
        '<ellipse cx="32" cy="52" rx="18" ry="5" fill="url(#cg)"/>'
        '<path d="M32 10C22.5 10 16 23.5 16 35C16 44.5 22.8 51 32 51C41.2 51 48 44.5 48 35C48 23.5 41.5 10 32 10Z" '
        'fill="url(#cg)" stroke="#1C1B22" stroke-width="2.2"/>'
        '<path d="M24 34H35" stroke="#F5B041" stroke-width="1.8" stroke-linecap="round"/>'
        '<path d="M27 39H39" stroke="#F5B041" stroke-width="1.8" stroke-linecap="round" stroke-opacity=".7"/>'
        '<circle cx="38" cy="34" r="1.5" fill="#E06C58"/></svg>')
PLATFORM = {"ig": "IG", "yt": "YT", "tt": "TT", "gh": "GH"}


def _history(run: Path, lang: str) -> str:
    """Every post checked so far, from the runs index; newest first, the current one marked."""
    idx = run.parent / "index.md"
    rows = []
    if idx.exists():
        for ln in idx.read_text(encoding="utf-8", errors="replace").splitlines():
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) >= 4 and re.match(r"\d{4}-\d{2}-\d{2}$", cells[0]):
                rows.append(cells)
    seen, items = set(), []
    for date, name, vtext, path in reversed(rows):
        d = Path(path).parent if path.endswith((".md", ".html")) else Path(path)
        if d.name in seen:
            continue
        seen.add(d.name)
        d = run.parent / d.name
        tones = []
        if (d / "findings.json").exists():
            tones = [_tone(v.get("verdict", "unknown")) for v in _computed(d)]
        summary = " · ".join(f"{t(k, lang)} {n}" for k, n in (
            ("html.stat_ok", tones.count("good")), ("html.stat_cond", tones.count("mid")),
            ("verdict.discard", tones.count("bad")), ("verdict.unknown", tones.count("none"))) if n) if tones else vtext
        worst = next((x for x in ("bad", "mid", "none", "good") if x in tones), "none")
        plat = PLATFORM.get(d.name.split("-")[1] if d.name.count("-") >= 2 else "", "•")
        now = d.name == run.name
        tag = "a" if (now or (d / "report.html").exists()) else "div"
        href = ' href="#overview"' if now else (f' href="../{html.escape(d.name, quote=True)}/report.html"' if tag == "a" else "")
        items.append(f'<{tag} class="message-box{" now" if now else ""}"{href}><span class="avatar a-{worst}">{plat}</span>'
                     f'<div class="message-content"><div class="message-header"><div class="name">{_esc(name)}</div></div>'
                     f'<p class="message-line">{_esc(summary)}</p>'
                     f'<p class="message-line time">{_esc(t("html.history_now", lang) + " · " if now else "")}{_esc(date)}</p></div></{tag}>')
    body = "".join(items) or f'<p class="notice">{t("html.history_empty", lang)}</p>'
    return (f'<aside class="messages-section"><div class="projects-section-header"><p>{t("html.history", lang)}</p></div>'
            f'<div class="messages">{body}</div></aside>')


def _split_scores(md: str) -> tuple[str, str]:
    """Pull the Scores section's table out of the markdown so the page can show bars instead."""
    names = "|".join(re.escape(n) for n in SECTIONS["scores"])
    m = re.search(rf"^(##\s*(?:{names})\b[^\n]*\n)(.*?)(?=^##\s|\Z)", md, re.M | re.S)
    if not m:
        return md, ""
    return md[:m.end(1)] + SCORES_MARK + "\n\n" + md[m.end():], m.group(2)


def _evidence(run: Path, lang: str) -> tuple[str, list[tuple[str, str, str]]]:
    imgs = [p for p in sorted((run / "frames").glob("*")) if p.suffix.lower() in IMAGE_EXT and p.is_file()]
    parts, nav = [], []
    if imgs:
        figs = "".join(
            f'<figure><img src="{html.escape(p.relative_to(run).as_posix(), quote=True)}" alt="{html.escape(p.name)}" loading="lazy">'
            f"<figcaption>{html.escape(p.relative_to(run).as_posix())}</figcaption></figure>" for p in imgs)
        parts.append(f'<section class="panel" id="captures"><h2>{t("html.evidence", lang)}</h2>'
                     f'<p class="muted">{t("html.evidence_note", lang)}</p>{figs}</section>')
        nav.append(("evidence", t("html.evidence", lang), "image"))
    st = run / "screen_text.md"
    if st.exists():
        text = re.sub(r"\A\s*# .*\n?", "", st.read_text(encoding="utf-8", errors="replace"))
        _, body, toc = md_to_html(f"## {t('html.screen_text', lang)}\n" + re.sub(r"^## ", "### ", text, flags=re.M), "e")
        parts.append(body)
        nav += [(sid, label, "text") for sid, label in toc]
    return "\n".join(parts), nav


def write(run: Path, lang: str = "en") -> Path | None:
    md = run / "report.md"
    if not md.exists():
        return None
    text, table_md = _split_scores(md.read_text(encoding="utf-8", errors="replace"))
    title, body, toc = md_to_html(text)
    body = body.replace(f"<h2>{SUMMARY_MARK}</h2>", f"<h2>{t('html.summary', lang)}</h2>")
    cards = _score_cards(run, lang)
    if cards:
        table = md_to_html(table_md)[1]
        detail = f"<details><summary>{t('html.scores_table', lang)}</summary>{table}</details>" if table.strip() else ""
        body = body.replace(f"<p>{SCORES_MARK}</p>", cards + detail)
    else:
        body = body.replace(f"<p>{SCORES_MARK}</p>", md_to_html(table_md)[1])
    blocks = {sid: blk for blk, sid in re.findall(r'(<section class="panel" id="(s\d+)">.*?</section>)', body, re.S)}
    by_name = {label: sid for sid, label in toc}
    pick = lambda key: next((by_name[n] for n in SECTIONS[key] if n in by_name), None)
    sc_id, cl_id = pick("scores"), pick("claims")
    scores_html = blocks.pop(sc_id, "") if sc_id else ""
    claims_html = blocks.pop(cl_id, "") if cl_id else ""
    rest_html = "".join(blk for sid, blk in blocks.items())
    evidence, _ = _evidence(run, lang)
    details, t_nav = _details(run, lang)
    views = (_answer(run, lang) + details
             + (f'<section class="view" id="scores">{scores_html}</section>' if scores_html else "")
             + f'<section class="view" id="evidence"><div class="projects-section-header"><h2>{t("html.evidence_all", lang)}</h2></div>'
             + claims_html + evidence + "</section>"
             + f'<section class="view" id="report"><div class="projects-section-header"><h2>{t("html.report_all", lang)}</h2></div>'
             + rest_html + "</section>")
    side = [f'<p class="side-label">{t("html.nav_tools", lang)}</p>',
            f'<a class="app-sidebar-link" href="#overview"><i class="i-plain"></i><span>{t("html.nav_overview", lang)}</span></a>']
    side += [f'<a class="app-sidebar-link" href="#{sid}"><i class="i-{tone}"></i><span>{_inline(label)}</span></a>'
             for sid, label, tone in t_nav]
    side.append(f'<p class="side-label">{t("html.nav_more", lang)}</p>')
    more = ([("scores", SECTIONS["scores"][0 if lang == "ko" else 1])] if scores_html else []) + [
        ("evidence", t("html.evidence_all", lang)), ("report", t("html.report_all", lang))]
    side += [f'<a class="app-sidebar-link" href="#{sid}"><i class="i-plain"></i><span>{_esc(label)}</span></a>' for sid, label in more]
    ids = ["overview"] + [sid for sid, _, _ in t_nav] + [sid for sid, _ in more]
    active = "".join(f'body:has(#{x}:target) .app-sidebar-link[href="#{x}"]' + ("," if k < len(ids) - 1 else "") for k, x in enumerate(ids))
    active += ',body:not(:has(.view:target)) .app-sidebar-link[href="#overview"]'
    active_css = active + "{background:var(--main);color:#fff}"
    url, who = _post_info(run)
    thumb = _thumb(run)
    page = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
            f"<title>{html.escape(title or 'candler')}</title><style>{STYLE}{active_css}</style></head><body>"
            f'<div class="app-container"><div class="app-header"><div class="app-header-left">'
            f'<a class="app-name" href="#overview">{LOGO}<span>candler</span></a><div class="search-wrapper"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>'
            f'<span>{_esc(url)}</span></div></div>'
            f'<div class="profile-btn">' + (f'<img src="{thumb}" alt="">' if thumb else "") + f'<span>{_esc(who)}</span></div></div>'
            f'<div class="app-content"><nav class="app-sidebar">{"".join(side)}</nav>'
            f'<main class="projects-section"><div class="views">{views}<p class="foot-note">{_esc(t("html.disclaimer", lang))}</p></div></main>{_history(run, lang)}</div></div>'
            f"</body></html>\n")
    out = run / "report.html"
    out.write_text(page, encoding="utf-8")
    return out
