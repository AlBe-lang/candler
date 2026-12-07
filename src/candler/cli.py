"""Command line: candler <command> ..."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from candler import __version__, config, runs
from candler.i18n import t


def _cfg(args) -> config.Config:
    cfg = config.load()
    if getattr(args, "lang", None):
        cfg.lang = args.lang
    return cfg


def cmd_collect(args) -> int:
    from candler.collect import collect
    cfg = _cfg(args)
    res = collect(args.url, cfg)
    print(f"▶ {res.url}\n  {t('cli.run_folder', cfg.lang)}: {res.run}")
    for n in res.notes:
        print(f"  · {n}")
    print(t("cli.collect_done" if res.status == "done" else "cli.collect_failed", cfg.lang))
    print(f"RUN={res.run}")
    return 0 if res.status == "done" else 1


def cmd_fetch(args) -> int:
    from candler.fetch import fetch
    cfg = _cfg(args)
    dest = fetch(args.source, Path(args.run))
    print(t("cli.fetched", cfg.lang, dest=dest))
    return 0


def cmd_scan(args) -> int:
    from candler import scan
    cfg = _cfg(args)
    rep = scan.scan(Path(args.dir))
    if args.json:
        print(json.dumps({"summary": scan.summary(rep), "hits": [h.__dict__ for h in rep.hits],
                          "permissions": rep.permissions, "code_hosts": dict(rep.code_hosts)}, ensure_ascii=False, indent=2))
    else:
        text = scan.to_text(rep, cfg.lang)
        if args.out:
            Path(args.out).write_text(text, encoding="utf-8")
            print(t("cli.scan_written", cfg.lang, path=args.out, **scan.summary(rep)["by_severity"]))
        else:
            sys.stdout.write(text)
    return 0


def cmd_verdict(args) -> int:
    from candler import verdict
    cfg = _cfg(args)
    out = verdict.compute(Path(args.run))
    w = max([len(o["name"] or "") for o in out] + [4])
    for o in out:
        why = " · ".join(t(k, cfg.lang) for k in o["why"])
        print(f"{(o['name'] or '').ljust(w)}  {o['kind']:<6} {t('verdict.' + o['verdict'], cfg.lang)}  {why}")
    return 1 if any(o["verdict"] == "input-error" for o in out) else 0


def cmd_check(args) -> int:
    from candler.check import check
    cfg = _cfg(args)
    run = Path(args.run).resolve()
    oks, fails = check(run, cfg.lang)
    for s in oks:
        print(f"  ✓ {s}")
    for s in fails:
        print(f"  ✗ {s}")
    if fails:
        print(t("check.fail", cfg.lang, n=len(fails)))
        return 1
    if runs.clear_active(run.parent, run):
        print(f"  · {t('check.marker_off', cfg.lang)}")
    from candler import report_html
    if (page := report_html.write(run, cfg.lang)):
        print(f"  · {t('check.html_written', cfg.lang, path=page)}")
    print(t("check.pass", cfg.lang, n=len(oks)))
    return 0


def cmd_report(args) -> int:
    from candler import report
    cfg = _cfg(args)
    p = report.write(Path(args.run), cfg.lang, overwrite=args.force)
    print(t("cli.report_written", cfg.lang, path=p))
    return 0


def cmd_guard(args) -> int:
    from candler import guard
    return guard.main()


def cmd_end(args) -> int:
    cfg = _cfg(args)
    print(t("cli.marker_off" if runs.clear_active(cfg.runs_dir) else "cli.not_active", cfg.lang))
    return 0


def cmd_status(args) -> int:
    cfg = _cfg(args)
    a = runs.active(cfg.runs_dir, cfg.active_ttl_hours)
    print(t("cli.active", cfg.lang, run=a) if a else t("cli.not_active", cfg.lang))
    return 0


def cmd_mcp(args) -> int:
    from candler import mcp_server
    return mcp_server.main()


def cmd_doctor(args) -> int:
    cfg = _cfg(args)
    print(f"candler {__version__} · Python {sys.version.split()[0]}")
    print(f"{t('cli.config', cfg.lang)}: {config.config_path()} ({'found' if config.config_path().is_file() else 'defaults'})")
    print(f"{t('cli.runs_dir', cfg.lang)}: {cfg.runs_dir}")
    print(f"{t('cli.cookies', cfg.lang)}: {'on · ' + cfg.cookies.browser + ':' + cfg.cookies.profile if cfg.cookies_usable else 'off'}")
    missing_required = False
    for tool, required in (("ffmpeg", True), ("ffprobe", True), ("git", True)):
        found = shutil.which(tool)
        mark = "✓" if found else ("✗" if required else "·")
        print(f"  {mark} {tool:<11} {found or t('cli.not_found_required', cfg.lang)}")
        missing_required |= required and not found
    return 1 if missing_required else 0


def _utf8_streams() -> None:
    """Windows consoles default to a legacy code page; scan output and Korean messages need UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if (getattr(stream, "encoding", "") or "").lower().replace("-", "") != "utf8" and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    _utf8_streams()
    p = argparse.ArgumentParser(prog="candler", description="Hold viral AI tools up to the light before you run them.")
    p.add_argument("--version", action="version", version=f"candler {__version__}")
    lang_help = "message and report language (default: config, then en)"
    p.add_argument("--lang", choices=["ko", "en"], help=lang_help)
    # --lang is also accepted after the subcommand; SUPPRESS keeps a value given before it.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--lang", choices=["ko", "en"], default=argparse.SUPPRESS, help=lang_help)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name: str, **kw) -> argparse.ArgumentParser:
        return sub.add_parser(name, parents=[common], **kw)

    s = add("collect", help="collect a post into a new run folder")
    s.add_argument("url"); s.set_defaults(fn=cmd_collect)
    s = add("fetch-repo", help="fetch code into quarantine without running it: a GitHub URL, npm:<name>[@ver], or pypi:<name>[==ver]")
    s.add_argument("source"); s.add_argument("--run", required=True); s.set_defaults(fn=cmd_fetch)
    s = add("scan", help="read-only static scan of a folder")
    s.add_argument("dir"); s.add_argument("--json", action="store_true"); s.add_argument("--out")
    s.set_defaults(fn=cmd_scan)
    s = add("verdict", help="compute the rule-based verdict from findings.json")
    s.add_argument("run"); s.set_defaults(fn=cmd_verdict)
    s = add("check", help="completeness check; PASS turns the inspection marker off")
    s.add_argument("run"); s.set_defaults(fn=cmd_check)
    s = add("report", help="write the report skeleton with every required section")
    s.add_argument("run"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_report)
    add("guard", help="Claude Code PreToolUse hook: reads hook JSON on stdin").set_defaults(fn=cmd_guard)
    add("end", help="turn the inspection marker off").set_defaults(fn=cmd_end)
    add("status", help="show the run being inspected").set_defaults(fn=cmd_status)
    add("doctor", help="check settings and external tools").set_defaults(fn=cmd_doctor)
    add("mcp", help="run the stdio MCP server (needs candler[mcp])").set_defaults(fn=cmd_mcp)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
