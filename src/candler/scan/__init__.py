"""`candler scan <dir>`: read-only static scan of what would be installed.

Every hit is a lead for the agent to read, not a verdict. Lines from tests,
fixtures, and examples are tagged so they can be told apart from code that
actually runs.
"""

from __future__ import annotations

import re
import tomllib
from collections import Counter
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
MAX_FILE = 2 * 1024 * 1024
CODE_EXT = {".js", ".mjs", ".cjs", ".ts", ".py", ".sh", ".json"}
EXAMPLE = re.compile(r"(^|/)(tests?|__tests__|fixtures|examples?|eval)/|\.(test|spec)\.[a-z]+$")
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
HOST = re.compile(r"https?://([A-Za-z0-9.-]+)")
SEVERITY_ORDER = ("CRITICAL", "HIGH", "MEDIUM", "LOW")


@dataclass
class Rule:
    id: str
    severity: str
    en: str
    ko: str
    rx: re.Pattern


@dataclass
class Hit:
    rule: str
    severity: str
    path: str
    line: int
    text: str
    example: bool


@dataclass
class Report:
    root: str
    files: int = 0
    hits: list[Hit] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    code_hosts: Counter = field(default_factory=Counter)
    doc_hosts: Counter = field(default_factory=Counter)
    extensions: Counter = field(default_factory=Counter)


def load_rules() -> list[Rule]:
    data = tomllib.loads(resources.files("candler.scan").joinpath("rules.toml").read_text(encoding="utf-8"))
    out = []
    for r in data["rule"]:
        fl = re.I if "i" in r.get("flags", "") else 0
        out.append(Rule(r["id"], r["severity"], r["en"], r["ko"], re.compile(r["pattern"], fl)))
    return out


MAGIC = ((b"\x7fELF", "ELF executable"), (b"MZ", "Windows executable"), (b"\xcf\xfa\xed\xfe", "Mach-O executable"),
         (b"\xce\xfa\xed\xfe", "Mach-O executable"), (b"\xca\xfe\xba\xbe", "Mach-O/Java binary"),
         (b"\x00asm", "WebAssembly"), (b"PK\x03\x04", "archive"), (b"\x1f\x8b", "archive"),
         (b"7z\xbc\xaf", "archive"), (b"Rar!", "archive"))


def _binary_kind(data: bytes) -> str | None:
    """Executables and archives cannot be read by this scan; report them so a person looks."""
    for magic, kind in MAGIC:
        if data.startswith(magic):
            return kind
    return None


def _is_text(data: bytes) -> bool:
    return b"\0" not in data[:8192]


def _frontmatter_permissions(rel: str, text: str) -> list[str]:
    """allowed-tools in SKILL.md frontmatter, inline or as a YAML list."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    out, inside = [], False
    for ln in lines[1:]:
        if ln.strip() == "---":
            break
        if ln.startswith("allowed-tools:"):
            inside = True
            out.append(f"{rel}: {ln.strip()}")
        elif inside and re.match(r"\s+-\s", ln):
            out.append(f"{rel}:   {ln.strip()}")
        elif inside:
            inside = False
    return out


def scan(root: Path, rules: list[Rule] | None = None) -> Report:
    rules = rules or load_rules()
    root = root.resolve()
    rep = Report(root=str(root))
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.is_symlink() or any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        rel = p.relative_to(root).as_posix()
        rep.files += 1
        rep.extensions[p.suffix.lower().lstrip(".") or "(none)"] += 1
        if p.stat().st_size > MAX_FILE:
            rep.hits.append(Hit("unscanned-large", "MEDIUM", rel, 0, f"{p.stat().st_size} bytes, not scanned", False))
            continue
        raw = p.read_bytes()
        if not _is_text(raw):
            kind = _binary_kind(raw)
            if kind:
                rep.hits.append(Hit("binary-file", "HIGH" if kind != "archive" else "MEDIUM", rel, 0, kind, False))
            continue
        text = raw.decode("utf-8", errors="replace")
        example = bool(EXAMPLE.search(rel))
        for i, line in enumerate(text.splitlines(), 1):
            for r in rules:
                if r.rx.search(line):
                    rep.hits.append(Hit(r.id, r.severity, rel, i, line.strip()[:200], example))
            if INVISIBLE.search(line):
                shown = INVISIBLE.sub(lambda m: f"⟨U+{ord(m.group(0)):04X}⟩", line.strip())
                rep.hits.append(Hit("invisible-unicode", "HIGH", rel, i, shown[:200], example))
        if p.name == "SKILL.md":
            rep.permissions += _frontmatter_permissions(rel, text)
        hosts = HOST.findall(text)
        if p.suffix.lower() in CODE_EXT:
            rep.code_hosts.update(hosts)
        elif p.suffix.lower() == ".md":
            rep.doc_hosts.update(hosts)
    return rep


def to_text(rep: Report, lang: str = "en", rules: list[Rule] | None = None) -> str:
    rules = rules or load_rules()
    names = {r.id: (r.ko if lang == "ko" else r.en) for r in rules}
    names["invisible-unicode"] = "보이지 않는 유니코드 문자" if lang == "ko" else "Invisible Unicode characters"
    names["binary-file"] = ("실행 파일·압축 파일 (내용 검사 못 함, 백신 검사 필요)" if lang == "ko"
                            else "Executables or archives (contents not inspected; scan with antivirus)")
    names["unscanned-large"] = "너무 커서 검사하지 않은 파일" if lang == "ko" else "Files too large to scan"
    ex_tag = "(시험·예시)" if lang == "ko" else "(test/example)"
    out: list[str] = []
    order = [r.id for r in rules] + ["invisible-unicode", "binary-file", "unscanned-large"]
    for rid in order:
        hits = [h for h in rep.hits if h.rule == rid]
        if not hits:
            continue
        out.append(f"### [{hits[0].severity}] {names[rid]} ({len(hits)})")
        for h in hits:
            out.append(f"  {ex_tag + ' ' if h.example else ''}{h.path}:{h.line}: {h.text}")
        out.append("")
    if rep.permissions:
        out.append("### [CHECK] " + ("도구 권한 선언 (Bash가 제한 없이 있으면 HIGH)" if lang == "ko"
                                     else "Declared tool permissions (unrestricted Bash = HIGH)"))
        out += [f"  {p}" for p in rep.permissions]
        out.append("")
    out.append("### [INFO] " + ("코드 파일 속 접속 호스트" if lang == "ko" else "Hosts referenced in code files"))
    out += [f"  {n:5d} {h}" for h, n in rep.code_hosts.most_common()]
    out.append("")
    out.append("### [INFO] " + ("문서 속 호스트 상위 10개" if lang == "ko" else "Top 10 hosts in docs"))
    out += [f"  {n:5d} {h}" for h, n in rep.doc_hosts.most_common(10)]
    out.append("")
    out.append(f"### [INFO] {rep.files} " + ("개 파일" if lang == "ko" else "files"))
    out += [f"  {n:5d} {e}" for e, n in rep.extensions.most_common(12)]
    return "\n".join(out) + "\n"


def summary(rep: Report) -> dict:
    by = Counter(h.severity for h in rep.hits if not h.example)
    return {"files": rep.files, "hits": len(rep.hits),
            "by_severity": {s: by.get(s, 0) for s in SEVERITY_ORDER},
            "examples": sum(h.example for h in rep.hits)}
