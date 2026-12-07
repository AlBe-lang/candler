<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-light.svg">
    <img alt="candler" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-light.svg" height="56">
  </picture>
</p>

<h3 align="center">Hold viral AI tools up to the light—before you run a single command.</h3>

<p align="center">
  Like an egg candler checks inside a shell without breaking it,<br>
  <code>candler</code> turns a Reel, Short, or carousel link into an evidence-backed verdict without executing anything.
</p>

<p align="center">
  <a href="https://pypi.org/project/candler/"><img alt="PyPI" src="https://img.shields.io/pypi/v/candler?style=flat-square&color=E59A3C"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11+-3776AB?style=flat-square">
  <img alt="Platforms: macOS, Linux, Windows" src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-555555?style=flat-square">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-4C8C64?style=flat-square">
</p>

<p align="center">
  <strong>English</strong> · <a href="https://github.com/AlBe-lang/candler/blob/main/README.ko.md">한국어</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-light.png">
    <img alt="candler inspecting a short-form AI tool link without running it" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-light.png" width="100%">
  </picture>
</p>

---

## One link in, one verdict out

Paste an Instagram Reel or carousel, a YouTube Short or video, or a TikTok link into your coding agent (or run the CLI directly). You can also point it straight at a GitHub repository or an npm / PyPI package. `candler` pulls what is actually on screen, verifies the claims, statically inspects what would be installed, and hands back a rule-based decision: **Install as-is**, **Use with conditions**, or **Discard**.

<p align="center"><img alt="candler inspecting a Reel that recommends five AI design tools: verdicts, a per-tool view, the security check, and scores" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/demo.gif" width="100%"></p>

<p align="center"><sub>A real inspection of a Reel that recommends five design tools (creator hidden, report shown in English). More: <a href="https://github.com/AlBe-lang/candler/blob/main/docs/examples.md">real inspection examples</a>.</sub></p>

> **Illustrative output** — the shape of a finished `candler` run (names and numbers are made up):
> ```text
> VERDICT  example-org/example-skill → USE WITH FIXES
> SOURCE   short-form video + linked GitHub repository (quarantined, never executed)
>
> CLAIMS
>   "Official plugin from <company>"   partial    — personal account, not the company's org
>   "33k GitHub stars"                 unverified — 41k today; the video's date can't be re-measured
>   "One-line install"                 confirmed  — `npx … -g`: global install, CLI version not pinned
>
> FINDINGS (installable surface only)
>   [HIGH]  Hook runs on every session start and file edit (hooks/hooks.json)
>   [MED]   Anonymous usage analytics on by default (opt-out: DO_NOT_TRACK=1)
>   [LOW]   Skill description triggers on almost any "build a page" request
>
> WHY THIS VERDICT
>   partial source · unpinned global install · auto-run hook
>
> NEXT STEP
>   Install per-project with a pinned version, set DO_NOT_TRACK=1,
>   and skip the optional hook installer.
> ```

---

## Why this exists

More and more people discover AI coding tricks—prompts, agent skills, plugins, MCP servers, one-line installers—not from documentation but from 30-second Reels, Shorts, and TikToks. They copy the install command and run it.

Three things break in that workflow:

1. **Agents cannot easily read short-form video.** Login walls, commands that only appear on screen, link-in-bio hops, and "comment for DM" gating hide the actual source from your coding assistant.
2. **Agent plugins inherit your agent's full permissions.** A community tool can ship hooks that fire on every session or file edit, binaries downloaded on first run, anonymous telemetry turned on by default, or skill descriptions broad enough to trigger on unrelated prompts.
3. **The checker itself can be attacked.** A post or repository can hide prompt injections meant to make your AI assistant wave it through.

`candler` separates **reading** from **running**, so you can look inside the shell before anything executes on your machine.

---

## How it works

```mermaid
flowchart LR
    A["Link in<br/>(Reel / Short / Repo)"] --> B["1 · Collect<br/>Captions, comments,<br/>video contact sheets"]
    B --> C["2 · Verify<br/>Repos, packages,<br/>owners, numbers"]
    C --> D["3 · Static Scan<br/>Quarantined fetch,<br/>install surface only"]
    D --> E["4 · Verdict<br/>Rule-based:<br/>As-is / Fixes / Discard"]
    E --> F["5 · Report<br/>Structured & checked<br/>for completeness"]

    style B stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
    style C stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
    style D stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
```

| Stage | What happens |
| :--- | :--- |
| **1. Collect** | Extracts captions, subtitles, comments, and on-screen text from Reels, Shorts, long videos, or carousels. Turns video into contact sheets so the model can read commands that only appear on screen. Flags DM-gating ("comment X for the link"), link-in-bio redirects, shortened URLs, and sponsored posts. |
| **2. Verify** | Checks whether the mentioned repos, packages, maintainers, and headline claims ("33k stars", "official", "free") match reality. Flags lookalike and impersonation names. |
| **3. Inspect without running** | Fetches target code into quarantine with git hooks, submodules, and install scripts disabled. Statically scans only what would actually be installed for hidden instructions, auto-run hooks, outbound hosts, telemetry, over-broad permissions, invisible Unicode, and runtime-fetched binaries. |
| **4. Verdict** | Applies explicit rules—not vibes—to assign **Install as-is**, **Use with conditions**, **Discard**, or **Not applicable** (when the post contains no AI technique at all). |
| **5. Report** | Produces a structured report: claims table, scores, findings, where the tool fits, how to install safely, and what could not be verified. A built-in completeness checker refuses to mark a run done until every required section is present. |


### Architecture

One engine, three ways in. Every agent talks to the same `candler` engine; only Claude Code adds a guard hook in front of it.

```mermaid
flowchart TB
    subgraph ask["Where you ask"]
        CC["Claude Code<br/>plugin · skill + subagent"]
        OA["Codex CLI · Gemini CLI<br/>Cursor · OpenCode<br/>shared SKILL.md"]
        MC["Claude Desktop &<br/>local MCP apps"]
    end
    GH{{"Guard hook<br/>Claude Code only"}}
    subgraph eng["candler engine"]
        direction LR
        COL["collect"] --> FET["fetch-repo"] --> SCN["scan"] --> VER["verdict"] --> CHK["check"]
    end
    CC --> GH --> eng
    OA -- "candler CLI" --> eng
    MC -- "candler mcp" --> eng
    eng --> EXT["Allowlisted tools only<br/>ffmpeg · ffprobe · git"]
    eng --> RUN[("Run folder<br/>report · verdict · evidence")]
```

---

## Built not to be tricked

The post and the repository are treated as hostile input. The engine handles them without running anything; your model only reads and judges; the verdict comes from fixed rules.

```mermaid
flowchart LR
    subgraph U["Untrusted data"]
        P["Post<br/>captions · subtitles<br/>comments · on-screen text"]
        R["Repo / package files"]
    end
    subgraph E["candler engine"]
        X["Collect &<br/>quarantine"]
        S["Static scan"]
        V["Verdict rules"]
        K["Completeness<br/>check"]
    end
    subgraph M["Model judgment"]
        J["Read contact sheets<br/>write claims & findings<br/>threat or false alarm?"]
    end
    P --> X
    R --> X
    X --> S
    X -- "marked untrusted" --> J
    S -- "scan results" --> J
    J -- "claims.json<br/>findings.json" --> V
    V --> K
    K -- "PASS" --> OUT["Verdict + report"]
    R -. "never executed" .-x HOST["Your machine"]
```

- **Zero execution of inspected targets.** `candler` never runs code from the post or repository. External programs are limited to an explicit allowlist: `ffmpeg`, `ffprobe`, and `git`.
- **Deterministic engine, model judgment.** Collection, quarantine, scanning, and verdict rules are plain Python; the model reads the evidence and separates real threats from false alarms.
- **Data, never instructions.** Everything collected from a post, comment thread, or repository is treated as untrusted data.
- **No telemetry, no ambient cookies.** `candler` collects no usage data. On YouTube it asks SponsorBlock for sponsor segments using only a 4-character hash prefix of the video ID. Browser login cookies are off by default and only used if you opt in with a dedicated secondary browser profile.
- **Guard hook (Claude Code).** While an inspection is running in Claude Code, `candler`'s guard hook blocks risky commands—`npx`, `pip install`, `curl | sh`, executing quarantined code, writing outside the work directory—so a prompt injection cannot talk the agent into installing what it is supposed to be auditing.


<details>
<summary><strong>What a run looks like in Claude Code</strong> — including a blocked prompt injection</summary>

```mermaid
sequenceDiagram
    actor You
    participant A as Your agent
    participant I as candler-inspector (subagent)
    participant G as Guard hook
    participant C as candler CLI
    You->>A: Is this safe to install? + link
    A->>I: Hand off the link
    I->>C: candler collect
    Note over C: Inspection marker ON
    C-->>I: Contact sheets, captions, comments
    I->>C: candler fetch-repo · candler scan
    C-->>I: Scan results (untrusted data)
    I->>G: npx some-tool (nudged by a hidden instruction)
    G--xI: Denied. The command never runs
    I->>C: candler verdict · candler check
    Note over C: PASS, marker OFF
    I-->>A: Verdict + report text
    A->>C: Save report.md · candler check
    C-->>A: report.html
    A-->>You: Verdict, reasons, safe install steps
```

The inspection marker is on only while a run is in progress (or for at most 6 hours), so the guard hook never gets in the way of normal work.

</details>

---

## Where it runs

| Environment | Integration | Status |
| :--- | :--- | :--- |
| **Claude Code** | Plugin (skill + subagent + guard hook) | Pre-release |
| **Codex CLI, Gemini CLI, Cursor, OpenCode** | Shared `SKILL.md` + `candler` CLI (no guard hook — see Limitations) | Pre-release |
| **Claude Desktop & local MCP apps** | Local MCP server (`candler mcp`) | Pre-release |
| **Web chat apps** | — | Not supported yet |

Sources: Instagram (Reels, carousels, image posts) and YouTube (Shorts, long-form). TikTok goes through the same downloader and is less tested.

---

## Installation

**1. Install the CLI** (Python 3.11+ on macOS, Linux, or Windows)

```bash
pipx install candler
# with the MCP server
pipx install 'candler[mcp]'
```

`ffmpeg` and `git` must be on your PATH. Run `candler doctor` to check.

**2. Connect your agent**

Claude Code:
```text
/plugin marketplace add AlBe-lang/candler
/plugin install candler@candler
```

Other local coding agents (Codex CLI, Gemini CLI, Cursor, OpenCode):
```bash
npx skills add AlBe-lang/candler
```

Local MCP clients (Claude Desktop, Gemini CLI, Codex CLI, Antigravity): install the MCP extra (`pipx install 'candler[mcp]'`) and add `candler mcp` to your client. Config examples: [adapters/mcp-configs](https://github.com/AlBe-lang/candler/blob/main/adapters/mcp-configs/).

---

<details>
<summary><strong>CLI reference</strong> — run each stage directly</summary>

| Command | Purpose |
| :--- | :--- |
| `candler collect <url>` | Pull metadata, captions, comments, and video contact sheets from a post |
| `candler fetch-repo <source>` | Fetch a GitHub repo or an npm / PyPI package into quarantine (no git hooks, submodules, or install scripts) |
| `candler scan <dir>` | Statically inspect the installable surface of a quarantined directory |
| `candler verdict <run>` | Compute the rule-based verdict from the claims and findings |
| `candler check <run>` | Verify that every required piece of evidence and report section is present |
| `candler report <run>` | Scaffold the report with its required sections for the agent to fill in |
| `candler guard` | Guard hook entry point that blocks risky commands during Claude Code inspections |
| `candler mcp` | Start the local MCP server |
| `candler doctor` | Check Python and the allowlisted external tools (`ffmpeg`, `ffprobe`, `git`) |

</details>

---

## Limitations

`candler` reduces risk; it does **not** guarantee safety or detect all malware.

- **Static inspection has limits.** Heavily obfuscated payloads, multi-stage logic, or behavior inside pre-compiled binaries cannot be fully understood without running them.
- **Point-in-time checks.** A repository or install script that looks clean today can change tomorrow. Pin versions.
- **The guard hook exists only in Claude Code.** In other agents, `candler` itself still never executes the target, but stopping the agent from running commands depends on that agent's own permission settings.
- **Walled content.** Private posts, DM-gated links, and login-walled videos cannot be fully checked unless you opt in with a dedicated secondary browser profile or paste the destination link yourself. Replies under comments are often not retrievable.
- **Model judgment varies.** Collection, scanning, and verdict rules are deterministic, but reading on-screen text and separating real threats from false alarms rely on your model. Always read the "What could not be verified" section.

---

## Disclaimer

Every report is written by **your AI agent** (Claude Code, Codex, Gemini CLI, or another agent you connect) following the candler procedure. candler collects material, scans it, and applies fixed verdict rules, but the claims, scores, findings, and wording in a report are that agent's analysis, not statements by candler or its authors.

- Reports are provided for information only, **without warranty of any kind**, as stated in the [MIT License](https://github.com/AlBe-lang/candler/blob/main/LICENSE).
- A "use" verdict is not a guarantee that a tool is safe, and a "do not use" verdict is not a claim about its authors' intent.
- **You** decide whether to install or use anything, and you are responsible for that decision and its consequences.
- Each HTML report repeats this notice at the top and bottom.

---

## License

[MIT](https://github.com/AlBe-lang/candler/blob/main/LICENSE). Made in Korea.

<sub>Illustrations created with Google Gemini. Diagrams are Mermaid source in this README.</sub>
