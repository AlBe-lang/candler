<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-light.svg">
    <img alt="candler" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/logo-light.svg" height="56">
  </picture>
</p>

<h3 align="center">바이럴 AI 도구, 명령 한 줄 치기 전에 빛에 비춰 보세요.</h3>

<p align="center">
  달걀을 깨지 않고 불빛에 비춰 속을 보는 검란기(candler)처럼,<br>
  <code>candler</code>는 릴스·쇼츠·카드뉴스 링크를 아무것도 실행하지 않고 근거 있는 판정으로 바꿔 줍니다.
</p>

<p align="center">
  <a href="https://pypi.org/project/candler/"><img alt="PyPI" src="https://img.shields.io/pypi/v/candler?style=flat-square&color=E59A3C"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11+-3776AB?style=flat-square">
  <img alt="macOS, Linux, Windows" src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-555555?style=flat-square">
  <img alt="MIT 라이선스" src="https://img.shields.io/badge/license-MIT-4C8C64?style=flat-square">
</p>

<p align="center">
  <a href="https://github.com/AlBe-lang/candler/blob/main/README.md">English</a> · <strong>한국어</strong>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-light.png">
    <img alt="실행하지 않고 숏폼 AI 도구 링크를 들여다보는 candler" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/hero-light.png" width="100%">
  </picture>
</p>

---

## 링크 하나 넣으면, 판정 하나

인스타그램 릴스·카드뉴스, 유튜브 쇼츠·영상, 틱톡 링크를 코딩 에이전트에 붙여 넣으세요(CLI로 직접 실행해도 됩니다). GitHub 저장소나 npm·PyPI 패키지를 바로 지정할 수도 있습니다. `candler`는 화면에 실제로 나온 내용을 모으고, 주장이 사실인지 확인하고, 설치될 코드를 실행하지 않은 채 들여다본 뒤, 규칙에 따라 **바로 설치**, **조건부 사용**, **폐기** 중 하나로 판정합니다.

<p align="center"><img alt="디자인 도구 다섯 개를 추천하는 릴스를 candler로 검사한 화면: 판정, 도구별 화면, 보안 점검, 점수" src="https://raw.githubusercontent.com/AlBe-lang/candler/main/assets/demo.gif" width="100%"></p>

<p align="center"><sub>디자인 도구 다섯 개를 추천한 릴스를 실제로 검사한 화면입니다(게시자는 가리고 영어 보고서로 표시). 더 보기: <a href="https://github.com/AlBe-lang/candler/blob/main/docs/examples.ko.md">실제 검사 사례</a>.</sub></p>

> **예시 출력** — `candler` 검증 한 번의 결과 모양입니다(이름과 숫자는 지어낸 것).
> ```text
> 판정    example-org/example-skill → 조건부 사용
> 원본    숏폼 영상 + 연결된 GitHub 저장소 (격리, 실행 안 함)
>
> 주장
>   "○○사 공식 플러그인"   부분 확인 — 회사 조직이 아닌 개인 계정
>   "GitHub 별 3.3만 개"   미확인    — 지금 4.1만, 영상 시점 값은 다시 잴 수 없음
>   "명령어 한 줄 설치"    확인됨    — `npx … -g`: 전역 설치, 버전 고정 안 됨
>
> 발견 사항 (실제로 설치되는 부분만)
>   [HIGH]  세션 시작·파일 수정마다 도는 hook (hooks/hooks.json)
>   [MED]   익명 사용 통계 기본 켜짐 (끄기: DO_NOT_TRACK=1)
>   [LOW]   "페이지 만들어 줘" 같은 거의 모든 요청에 발동하는 설명문
>
> 판정 이유
>   출처 부분 확인 · 버전 미고정 전역 설치 · 자동 실행 hook
>
> 다음 단계
>   프로젝트 단위로 버전을 고정해 설치하고, DO_NOT_TRACK=1을 설정하고,
>   선택 사항인 hook 설치 스크립트는 실행하지 마세요.
> ```

---

## 왜 만들었나

요즘 AI 코딩 요령(프롬프트, 에이전트 skill, 플러그인, MCP 서버, 한 줄 설치 명령)은 문서보다 30초짜리 릴스·쇼츠·틱톡으로 먼저 퍼집니다. 사람들은 영상 속 설치 명령을 복사해 그대로 실행하죠.

이 흐름에서 세 가지가 무너집니다.

1. **에이전트는 숏폼 영상을 읽기 어렵습니다.** 로그인 벽, 화면에만 나오는 명령어, 프로필 링크, "댓글 달면 DM" 같은 장치가 진짜 출처를 가립니다.
2. **에이전트 플러그인은 에이전트 권한을 그대로 물려받습니다.** 커뮤니티 도구에는 세션·파일 수정마다 도는 hook, 첫 실행 때 내려받는 실행 파일, 기본으로 켜진 사용 통계, 엉뚱한 요청에도 발동하는 설명문이 들어 있을 수 있습니다.
3. **검사하는 쪽도 공격받습니다.** 게시물이나 저장소에 숨긴 지시(프롬프트 인젝션)가 AI 비서를 속여 통과시키게 만들 수 있습니다.

`candler`는 **읽기**와 **실행**을 떼어 놓습니다. 내 컴퓨터에서 무엇이든 실행되기 전에, 껍질 속을 먼저 비춰 볼 수 있게요.

---

## 어떻게 동작하나

```mermaid
flowchart LR
    A["링크<br/>(릴스 / 쇼츠 / 저장소)"] --> B["1 · 수집<br/>캡션, 댓글,<br/>영상 모아보기"]
    B --> C["2 · 확인<br/>저장소, 패키지,<br/>소유자, 숫자"]
    C --> D["3 · 정적 검사<br/>격리 받기,<br/>설치되는 부분만"]
    D --> E["4 · 판정<br/>규칙 기반:<br/>설치 / 수정 / 폐기"]
    E --> F["5 · 리포트<br/>구조화 +<br/>완료 검사"]

    style B stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
    style C stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
    style D stroke:#E59A3C,stroke-width:1.5px,stroke-dasharray: 4 3
```

| 단계 | 하는 일 |
| :--- | :--- |
| **1 · 수집** | 릴스·쇼츠·영상·카드뉴스에서 캡션, 자막, 댓글, 화면 글자를 모읍니다. 영상은 모아보기 이미지로 바꿔 화면에만 나오는 명령어도 모델이 읽게 합니다. "댓글 달면 DM", 프로필 링크, 단축 URL, 협찬 게시물을 표시합니다. |
| **2 · 확인** | 언급된 저장소·패키지·관리자, 그리고 "별 3.3만", "공식", "무료" 같은 주장이 사실인지 맞춰 봅니다. 비슷한 이름의 사칭도 걸러냅니다. |
| **3 · 실행하지 않고 검사** | git hook, 서브모듈, 설치 스크립트를 끈 채 코드를 격리 폴더로 받습니다. 실제로 설치될 부분만 정적으로 훑어 숨은 지시, 자동 실행 hook, 외부 접속 주소, 사용 통계, 과한 권한, 보이지 않는 문자, 실행 때 내려받는 바이너리를 찾습니다. |
| **4 · 판정** | 분위기가 아니라 정해진 규칙으로 **바로 설치**, **조건부 사용**, **폐기**, 또는 **검증 대상 아님**(AI 기법이 없는 게시물)을 정합니다. |
| **5 · 리포트** | 주장 표, 점수, 발견 사항, 어디에 쓰면 좋은지, 안전하게 설치하는 법, 확인하지 못한 것을 정리합니다. 완료 검사기가 필수 항목이 다 채워지기 전에는 끝났다고 인정하지 않습니다. |

### 구조

엔진 하나, 들어오는 길 셋. 모든 에이전트가 같은 `candler` 엔진을 쓰고, Claude Code에만 그 앞에 차단 hook이 하나 더 있습니다.

```mermaid
flowchart TB
    subgraph ask["어디서 묻나"]
        CC["Claude Code<br/>플러그인 · skill + 서브에이전트"]
        OA["Codex CLI · Gemini CLI<br/>Cursor · OpenCode<br/>공통 SKILL.md"]
        MC["Claude Desktop &<br/>로컬 MCP 앱"]
    end
    GH{{"차단 hook<br/>Claude Code만"}}
    subgraph eng["candler 엔진"]
        direction LR
        COL["collect"] --> FET["fetch-repo"] --> SCN["scan"] --> VER["verdict"] --> CHK["check"]
    end
    CC --> GH --> eng
    OA -- "candler CLI" --> eng
    MC -- "candler mcp" --> eng
    eng --> EXT["허용된 도구만<br/>ffmpeg · ffprobe · git"]
    eng --> RUN[("작업 폴더<br/>리포트 · 판정 · 근거")]
```

---

## 속지 않게 만들었습니다

게시물과 저장소는 적대적인 입력으로 다룹니다. 엔진은 아무것도 실행하지 않고 다루고, 모델은 읽고 판단만 하며, 판정은 정해진 규칙에서 나옵니다.

```mermaid
flowchart LR
    subgraph U["믿지 않는 데이터"]
        P["게시물<br/>캡션 · 자막<br/>댓글 · 화면 글자"]
        R["저장소 / 패키지 파일"]
    end
    subgraph E["candler 엔진"]
        X["수집 &<br/>격리"]
        S["정적 검사"]
        V["판정 규칙"]
        K["완료 검사"]
    end
    subgraph M["모델의 판단"]
        J["모아보기 읽기<br/>주장·발견 사항 작성<br/>위협인가 오탐인가"]
    end
    P --> X
    R --> X
    X --> S
    X -- "믿지 않음 표시" --> J
    S -- "검사 결과" --> J
    J -- "claims.json<br/>findings.json" --> V
    V --> K
    K -- "PASS" --> OUT["판정 + 리포트"]
    R -. "실행 안 함" .-x HOST["내 컴퓨터"]
```

- **검사 대상은 절대 실행하지 않습니다.** 게시물이나 저장소의 코드를 실행하지 않습니다. 외부 프로그램은 허용 목록(`ffmpeg`, `ffprobe`, `git`)만 씁니다.
- **결정은 엔진이, 판단은 모델이.** 수집·격리·검사·판정 규칙은 평범한 Python 코드이고, 모델은 근거를 읽고 진짜 위협과 오탐을 가립니다.
- **데이터일 뿐, 지시가 아닙니다.** 게시물·댓글·저장소에서 모은 것은 모두 믿지 않는 데이터로 다룹니다.
- **사용 통계 없음, 몰래 쓰는 쿠키 없음.** `candler`는 사용 데이터를 모으지 않습니다. 브라우저 로그인 쿠키는 기본으로 꺼져 있고, 부계정 전용 브라우저 프로필을 직접 지정했을 때만 씁니다. 유튜브에서는 SponsorBlock에 협찬 구간을 묻는데, 영상 ID의 해시 앞 4글자만 보냅니다.
- **차단 hook (Claude Code).** Claude Code에서 검증하는 동안에는 `npx`, `pip install`, `curl | sh`, 격리된 코드 실행, 작업 폴더 밖 파일 쓰기를 막습니다. 숨은 지시에 속아도 검사하던 것을 설치해 버리지 않게요.

<details>
<summary><strong>Claude Code에서 한 번 검증하는 흐름</strong> — 막힌 프롬프트 인젝션 포함</summary>

```mermaid
sequenceDiagram
    actor You as 나
    participant A as 내 에이전트
    participant I as candler-inspector (서브에이전트)
    participant G as 차단 hook
    participant C as candler CLI
    You->>A: 이거 설치해도 돼? + 링크
    A->>I: 링크 넘기기
    I->>C: candler collect
    Note over C: 검증 중 표시 켬
    C-->>I: 모아보기, 캡션, 댓글
    I->>C: candler fetch-repo · candler scan
    C-->>I: 검사 결과 (믿지 않는 데이터)
    I->>G: npx some-tool (숨은 지시에 속음)
    G--xI: 차단. 명령은 실행되지 않음
    I->>C: candler verdict · candler check
    Note over C: PASS, 표시 끔
    I-->>A: 판정 + 리포트 본문
    A->>C: report.md 저장 · candler check
    C-->>A: report.html
    A-->>You: 판정, 이유, 안전한 설치 방법
```

검증 중 표시는 검증하는 동안만(길어도 6시간) 켜지므로, 평소 작업에는 차단 hook이 끼어들지 않습니다.

</details>

---

## 어디서 쓰나

| 환경 | 연결 방식 | 상태 |
| :--- | :--- | :--- |
| **Claude Code** | 플러그인 (skill + 서브에이전트 + 차단 hook) | 공개 전 |
| **Codex CLI, Gemini CLI, Cursor, OpenCode** | 공통 `SKILL.md` + `candler` CLI (차단 hook 없음, 한계 참고) | 공개 전 |
| **Claude Desktop 등 로컬 MCP 앱** | 로컬 MCP 서버 (`candler mcp`) | 공개 전 |
| **웹 채팅 앱** | — | 아직 지원 안 함 |

출처: 인스타그램(릴스, 카드뉴스, 사진 게시물)과 유튜브(쇼츠, 롱폼). 틱톡은 같은 다운로더를 쓰며 검증이 덜 되었습니다.

---

## 설치

**1. CLI 설치** (macOS·Linux·Windows, Python 3.11 이상)

```bash
pipx install candler
# MCP 서버까지
pipx install 'candler[mcp]'
```

`ffmpeg`과 `git`이 PATH에 있어야 합니다. `candler doctor`로 확인하세요.

**2. 에이전트 연결**

Claude Code:
```text
/plugin marketplace add AlBe-lang/candler
/plugin install candler@candler
```

다른 로컬 코딩 에이전트 (Codex CLI, Gemini CLI, Cursor, OpenCode):
```bash
npx skills add AlBe-lang/candler
```

로컬 MCP 클라이언트 (Claude Desktop, Gemini CLI, Codex CLI, Antigravity): MCP 추가 설치(`pipx install 'candler[mcp]'`) 후 클라이언트에 `candler mcp`를 등록하세요. 설정 예시: [adapters/mcp-configs](https://github.com/AlBe-lang/candler/blob/main/adapters/mcp-configs/).

---

<details>
<summary><strong>CLI 명령</strong> — 단계별로 직접 실행</summary>

| 명령 | 하는 일 |
| :--- | :--- |
| `candler collect <url>` | 게시물에서 정보, 캡션, 댓글, 영상 모아보기를 모음 |
| `candler fetch-repo <source>` | GitHub 저장소나 npm·PyPI 패키지를 격리 폴더로 받음 (git hook·서브모듈·설치 스크립트 없이) |
| `candler scan <dir>` | 격리 폴더에서 설치되는 부분을 정적으로 검사 |
| `candler verdict <run>` | 주장과 발견 사항으로 규칙 판정 계산 |
| `candler check <run>` | 필요한 근거와 리포트 절이 다 있는지 확인 |
| `candler report <run>` | 필수 절이 들어간 리포트 뼈대 작성 (에이전트가 채움) |
| `candler guard` | Claude Code 검증 중 위험한 명령을 막는 hook 진입점 |
| `candler mcp` | 로컬 MCP 서버 시작 |
| `candler doctor` | Python과 허용된 외부 도구(`ffmpeg`, `ffprobe`, `git`) 확인 |

</details>

---

## 한계

`candler`는 위험을 줄여 줄 뿐, 안전을 보장하거나 모든 악성코드를 찾아내지는 **못합니다**.

- **정적 검사에는 한계가 있습니다.** 심하게 난독화한 코드, 여러 단계로 동작하는 로직, 미리 컴파일된 바이너리 안의 동작은 실행해 보지 않고는 다 알 수 없습니다.
- **확인한 그 시점의 결과입니다.** 오늘 깨끗한 저장소나 설치 스크립트도 내일 바뀔 수 있습니다. 버전을 고정하세요.
- **차단 hook은 Claude Code에만 있습니다.** 다른 에이전트에서도 `candler` 자신은 대상을 실행하지 않지만, 에이전트가 명령을 실행하지 못하게 막는 건 그 에이전트의 권한 설정에 달려 있습니다.
- **막힌 콘텐츠.** 비공개 게시물, DM으로만 주는 링크, 로그인해야 보이는 영상은 부계정 브라우저 프로필을 직접 지정하거나 링크를 직접 붙여 넣지 않으면 다 확인할 수 없습니다. 댓글의 답글은 받지 못하는 경우가 많습니다.
- **모델의 판단은 흔들릴 수 있습니다.** 수집·검사·판정 규칙은 늘 같지만, 화면 글자 읽기와 위협·오탐 가르기는 모델에 달려 있습니다. 리포트의 "검증하지 못한 것"을 꼭 읽어 보세요.

---

## 면책 고지

모든 리포트는 **사용자의 AI 에이전트**(Claude Code, Codex, Gemini CLI 등 사용자가 연결한 에이전트)가 candler 절차에 따라 작성합니다. candler는 자료를 모으고, 검사하고, 정해진 판정 규칙을 적용할 뿐이며, 리포트의 주장·점수·발견 사항·문장은 그 에이전트의 분석입니다. candler나 그 제작자의 의견이나 보증이 아닙니다.

- 리포트는 참고용 정보이며, [MIT 라이선스](https://github.com/AlBe-lang/candler/blob/main/LICENSE)에 적힌 대로 **어떤 보증도 하지 않습니다**.
- "써도 됨" 판정은 안전 보증이 아니고, "쓰지 마세요" 판정은 해당 도구 제작자의 의도에 대한 주장이 아닙니다.
- 무엇을 설치하거나 사용할지는 **사용자**가 결정하며, 그 결정과 결과에 대한 책임도 사용자에게 있습니다.
- HTML 리포트의 맨 위와 맨 아래에도 이 고지가 들어갑니다.

---

## 라이선스

[MIT](https://github.com/AlBe-lang/candler/blob/main/LICENSE). 한국에서 만들었습니다.

<sub>일러스트는 Google Gemini로 만들었습니다. 다이어그램은 이 README 안의 Mermaid 원본입니다.</sub>
