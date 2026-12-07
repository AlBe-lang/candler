# Real inspection examples

**English** · [한국어](examples.ko.md)

These are real `candler` runs on AI tools recommended in Instagram Reels in December 2026. The creators of the posts are left out: the point is what the tools do, not who shared them. Each result is a snapshot of the version named. The tools may have changed since, so inspect again before you install.

None of these tools contained malicious code. That is the usual case. What `candler` mostly finds is a gap between what the post says and what installing actually does.

---

## 1. A design plugin that runs hooks the post never mentioned

**Impeccable** (`pbakaus/impeccable`, plugin 4.13.1) → **Use with conditions**

| | |
|---|---|
| What the post said | Gives Claude a design language to review and polish typography, layout, spacing, and animation. |
| What was found | The official repository, and it does what the post says. It also does three things the post never mentions. |

- **Hooks run on install.** Installing the plugin wires three hooks: session start, after every Edit/Write, and end of turn. Its own README says they run outside model approval.
- **Telemetry is on by default.** The installer asks once and the default is yes. It sends the design directions shown and chosen anonymously, and checks for updates daily. `DO_NOT_TRACK=1` turns it off.
- **A binary is downloaded at runtime.** A Rust engine comes from GitHub Releases on first use. Its sha256 is pinned in the repository and its source is public, but whether the release binary matches the source was not checked.

**Before installing:** set `DO_NOT_TRACK=1`, and decide whether you want a hook after every edit.

## 2. A browser MCP server that keeps your logins

**Playwright MCP** (`@playwright/mcp` 0.0.86, published by Microsoft) → **Use with conditions**

| | |
|---|---|
| What the post said | Claude opens the site it built, tests it, takes screenshots, and fixes it. |
| What was found | The official Microsoft release. No install scripts, no telemetry. |

- **Personal data: caution.** By default it uses a persistent browser profile on disk, so site login cookies can carry over into later sessions while the agent can open any site.
- **Version pinning.** The common install line uses `@latest`. Pin the version instead (`@playwright/mcp@0.0.86`).
- **Not inspected:** the `playwright` 1.66 alpha dependency and the browser binaries Playwright downloads separately.

**Before installing:** run it with `--isolated` and pin the version.

## 3. A "free" video app that sends your scripts to AI services

**MoneyPrinterTurbo** (`harry0703/MoneyPrinterTurbo`, PyPI `mpt` 1.3.11) → **Use with conditions**

| | |
|---|---|
| What the post said | One topic in, a finished short video out (script, voice, subtitles, music, editing), installed in two terminal lines, for free. |
| What was found | The repository, star count, MIT licence, latest version, and PyPI name all match the post. There is no install-time execution and no code that reads tokens and sends them away. |

- **Sending data out: caution.** It sends your topic and script to whichever LLM and text-to-speech services you pick. More than 100 providers are built in, including some little-known relays.
- **Tokens and API keys: caution.** Optional providers use your own Claude Code login or a Codex (ChatGPT) OAuth login, so the app spends your subscription.
- **"Free"** holds only with Ollama, Edge TTS, and free Pexels/Pixabay keys.
- **Not inspected:** about 30 dependencies, the ffmpeg binary, the Windows executable, and the Docker image.

**Before installing:** use a virtual environment, pin `mpt==1.3.11`, and leave the subscription-login providers and auto-upload off unless you need them.

---

## False alarms are part of the job

A static scanner flags patterns, not intent. In these runs the agent reviewed every CRITICAL and HIGH hit and set most aside, with the reason recorded in the report:

| Scanner hit | What it actually was |
|---|---|
| "Reads AI tokens" (CRITICAL) | The word `.npmrc` in a documentation sentence, and an environment variable named in a code comment |
| "Obfuscated code" (CRITICAL) | A minified copy of a public screenshot library; base64 decoding of an API response |
| "Sends data out" (HIGH) | Requests to a local server on `localhost` |
| "Hidden instructions" (HIGH) | Output-format notes such as "show only the human-readable lines" |

Every set-aside hit stays visible under **false alarms** in the report, so you can check the judgement yourself.

---

The verdicts above are an AI agent's analysis of public material at the time of inspection. They are not a statement about the authors, and the decision to install rests with you.
