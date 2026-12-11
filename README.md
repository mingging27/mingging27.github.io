# mingging27.log — AI 자동 발행 기술 블로그

커밋 기록이나 메모를 넣으면 글로 정리해서 GitHub Pages 에 올려 주는 블로그입니다.
서버도, 유료 호스팅도, 데이터베이스도 쓰지 않습니다. 빌드는 `python3 build.py` 한 번이라 10초 안쪽입니다.

- 정적 사이트: `build.py` (Python) → `dist/` → GitHub Pages
- 글감 4가지: **커밋·에러 기록**, **AI 대화 Q&A**, **프로젝트 소개**, **자동화 파이프라인**
- 글을 만드는 방법 4가지: 그냥 `.md` 추가 / Actions 에서 수동 실행 / 다른 저장소에서 자동 전송 / `inbox/` 에 파일 드롭
- 달마다 나가는 비용: **0원** (공개 저장소 기준)

처음 한 번만 아래 순서대로 하면 됩니다. 10~15분 걸립니다.

> **현재 배포 상태 (2026-12-11)** — 사이트는 <https://mingging27.github.io> 에 살아 있습니다.
> 다만 저장소에 `.github/workflows 3개` 를 아직 올리지 못해서(푸시에 쓴 GitHub 앱에 `workflows` 권한이 없음)
> **`gh-pages` 브랜치에 빌드 결과를 올리는 방식**으로 배포되어 있습니다. 그래서 지금은 글을 추가하면
> `python3 build.py` 후 `dist/` 를 `gh-pages` 에 푸시해야 사이트에 반영됩니다.
> 아래 3)·4) 단계와 워크플로 파일을 올리면 글을 커밋할 때 자동으로 배포되는 원래 구조로 돌아갑니다.

---

## 1. 처음 설치 (한 번만)

### 1) 저장소 만들기

1. <https://github.com/new> 를 엽니다.
2. **Repository name** 에 정확히 `mingging27.github.io` 를 넣습니다.
   (이 이름이어야 주소가 `https://mingging27.github.io` 가 됩니다.)
3. **Public** 을 고릅니다. (Pages 를 무료로 쓰려면 공개여야 합니다.)
4. **Add a README file** 은 체크하지 않습니다.
5. **Create repository** 를 누릅니다.

### 2) 파일 올리기

이 폴더(`auto-tech-blog/`)의 내용을 저장소에 올립니다. 둘 중 편한 쪽으로 하세요.

**A. git 명령으로 (권장)**

```bash
cd auto-tech-blog
git init -b main
git add .
git commit -m "init: 블로그"
git remote add origin https://github.com/mingging27/mingging27.github.io.git
git push -u origin main
```

**B. 웹에서 끌어다 놓기**

저장소 페이지에서 **Add file** → **Upload files** 를 열고, 폴더를 통째로 끌어다 놓습니다.
macOS 는 Finder 에서 `⌘ + Shift + .` 를 눌러야 `.github` 같은 숨은 폴더가 보입니다.
올린 뒤에 **`.github/workflows/` 안의 파일 3개가 실제로 올라갔는지** 꼭 확인하세요. 이게 빠지면 자동화가 돌지 않습니다.

### 3) Pages 켜기

1. 저장소 위쪽 **Settings** 를 누릅니다.
2. 왼쪽 메뉴에서 **Pages** 를 누릅니다.
3. **Build and deployment** 아래 **Source** 를 **GitHub Actions** 로 바꿉니다. (기본값은 `Deploy from a branch` 입니다.)

### 4) Actions 권한 바꾸기 (자동 발행에 필요)

1. **Settings** → 왼쪽 메뉴 **Actions** → **General**.
2. 맨 아래 **Workflow permissions** 에서 **Read and write permissions** 를 고르고 **Save**.

이걸 안 하면 자동 발행 워크플로가 글을 커밋하는 순간 `403` 으로 멈춥니다.

### 5) Gemini 키 넣기 (선택)

키가 없어도 동작합니다. 다만 그때는 AI가 쓰지 않고 **규칙 기반 초안**(메모를 그대로 구조에 맞춰 넣은 글)이 나옵니다.

1. <https://aistudio.google.com/apikey> 에서 **Create API key** 로 키를 만듭니다.
2. 저장소의 **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
3. **Name** 에 `GEMINI_API_KEY`, **Secret** 에 방금 만든 키를 붙여 넣고 **Add secret**.

무료 등급은 분당·일일 요청 한도가 있습니다. 한도를 넘으면 로그에 `429` 가 남고, 그 회차는 규칙 기반 초안으로 대체됩니다.

### 6) 첫 배포

1. 저장소 위쪽 **Actions** 탭을 누릅니다.
2. 왼쪽에서 **Deploy** 를 고르고 **Run workflow** → **Run workflow**.
3. 1~2분 뒤 `https://mingging27.github.io` 를 열어 봅니다.

이미 들어 있는 샘플 글 3개가 보이면 설치 끝입니다.

---

## 2. 글을 올리는 네 가지 방법

| 방법 | 무엇을 넣나 | 어디서 |
| --- | --- | --- |
| 그냥 쓰기 | `posts/` 에 `.md` 파일 추가 | 편집기 |
| 수동 실행 | 짧은 메모, 또는 저장소+커밋 SHA | Actions → Auto Post → Run workflow |
| 다른 저장소에서 자동 | 프로젝트를 push | 그 저장소에 `send-to-blog.yml` 설치 |
| 받은편지함 | `.md` / `.txt` 파일 | `inbox/` 에 넣고 push |

### 방법 1 — 그냥 마크다운으로 쓰기

`posts/2026-12-20-글-주소.md` 처럼 파일을 만들고 맨 위에 아래 형식을 넣습니다. 나머지는 마크다운입니다.

```markdown
---
title: 글 제목
date: 2026-12-20 21:00:00
summary: 목록에 보일 한 줄 요약.
tags: [ESP32, 트러블슈팅]
---

본문...
```

`push` 하면 `Deploy` 워크플로가 자동으로 돌아 10초쯤 뒤 반영됩니다.

### 방법 2 — Actions 에서 한 번만 실행

**Actions** → **Auto Post** → **Run workflow** 를 열면 입력 칸이 나옵니다.

| 입력 | 설명 |
| --- | --- |
| `mode` | 글 스타일. `auto` 면 내용을 보고 알아서 고릅니다 |
| `memo` | 짧은 메모. 한 줄짜리 입력이라 긴 글은 `inbox/` 를 쓰세요 |
| `memo_file` | 저장소 안 메모 파일 경로 (예: `inbox/qna-ble.txt`) |
| `repo` + `sha` | 커밋 기록으로 글을 만들 때. 예: `mingging27/esp32-s3-mini-pet` + 커밋 해시 |
| `project` | 글에 표시할 프로젝트 이름 |
| `dry_run` | `true` 면 커밋하지 않고 로그에 결과만 보여 줍니다 |

처음에는 `dry_run: true` 로 한 번 돌려 보고, 결과가 괜찮으면 `false` 로 다시 돌리는 걸 권합니다.
`dry_run` 결과는 Actions 로그의 `===== dry-run: ... =====` 아래에 그대로 찍힙니다.

### 방법 3 — 다른 저장소에서 완전 자동

프로젝트를 push 할 때마다 블로그 글이 생기게 합니다.

1. **블로그 저장소**에서 토큰을 만듭니다: **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
   - **Repository access**: `Only select repositories` → 블로그 저장소만 선택
   - **Permissions** → **Repository permissions** → **Contents**: `Read and write`
2. 토큰을 복사해 둡니다. (창을 닫으면 다시 볼 수 없습니다.)
3. **프로젝트 저장소** → **Settings** → **Secrets and variables** → **Actions** → **New repository secret** → Name `BLOG_PAT`, Secret 에 토큰.
4. `templates/send-to-blog.yml` 을 프로젝트 저장소의 `.github/workflows/send-to-blog.yml` 로 복사해 push.

이제 그 프로젝트에서 push 할 때마다 커밋 메시지와 변경 요약이 블로그로 넘어가고, 블로그 쪽에서 글이 만들어져 발행됩니다.
`typo`, `오타`, `wip`, `chore(deps)`, 변경 4줄 미만 커밋은 자동으로 건너뜁니다. 강제로 빼려면 커밋 메시지에 `[skip blog]` 를 넣으세요.

### 방법 4 — 받은편지함 (`inbox/`)

AI에게 물어본 대화를 그대로 복사해 파일로 저장하고 `inbox/` 에 넣으면, push 하는 순간 글로 정리되고 원본은 `inbox/archive/` 로 옮겨집니다.

```bash
# 예: AI 대화 복붙
pbpaste > inbox/qna-ble-ams.txt     # macOS
git add inbox && git commit -m "memo: ble ams" && git push
```

파일 이름 앞머리로 스타일이 정해집니다.

| 파일 이름 | 스타일 | 결과 태그 |
| --- | --- | --- |
| `qna-*.txt`, `qa-*.txt`, `deep-*.txt` | deep-dive | `#딥다이브` `#Q&A` |
| `project-*.md`, `readme-*.md` | project-intro | `#프로젝트` |
| `auto-*.txt`, `automation-*.txt` | automation | `#자동화` |
| `fix-*.txt`, `log-*.txt` | troubleshooting | (AI가 정함) |

이름 규칙을 안 쓰고 파일 맨 위에 한 줄로 지정해도 됩니다.

```
mode: deep-dive
project: esp32-s3-pet
```

---

## 3. 글 스타일 네 가지

| mode | 넣는 것 | 글 구조 |
| --- | --- | --- |
| `troubleshooting` | 커밋·에러 로그·고친 과정 | 문제 → 원인 → 해결 → (남은 것) |
| `deep-dive` | AI 대화, 교안 밖 개념 질문 | 질문 → 핵심 답변 → 실무·보안 맥락 |
| `project-intro` | README, 기획서 | 왜 만들었나 → 핵심 구조 → 기술 스택 → 설계에서 신경 쓴 것 |
| `automation` | 워크플로 파일, 자동화 메모 | 만든 이유 → 자동화 흐름(트리거 → 처리 → 결과) → 비용·주의점 |

네 스타일 모두 자랑하는 문장, 이모지, 인사말을 쓰지 않도록 프롬프트에 고정해 두었습니다.
자료에 없는 내용은 쓰지 않고, 모르는 부분은 "확인하지 못했다"로 남깁니다.

메모를 쓸 때 아래 표시를 넣어 두면 규칙 기반 초안에서도 그 구조를 그대로 살립니다.

```
문제: ...
원인: ...
해결: ...
```

---

## 4. 글 파일 형식

```markdown
---
title: 텔레그램 400 에러 고치기
date: 2026-12-12 09:00:00
summary: 목록에 보일 한 줄.
tags: [텔레그램, 트러블슈팅]
mode: troubleshooting
ai_assisted: true
project: campus-alert-bot
source_repo: mingging27/campus-alert-bot
source_commit: 3f9c2a1...
---
```

| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `title` | O | 글 제목 |
| `date` | O | 정렬·표시에 사용 (KST) |
| `summary` | | 목록과 RSS 설명. 없으면 본문 앞부분 |
| `tags` | | `#태그` 로 표시되고 태그 페이지가 생깁니다 |
| `mode` | | 위 네 가지 중 하나 (표시용) |
| `ai_assisted` | | `true` 면 글 아래에 "자동 정리" 안내가 붙습니다 |
| `project` | | 프로젝트 이름 표시 |
| `source_repo` / `source_commit` | | 출처 커밋 링크가 글 아래에 붙습니다 |
| `draft` | | `true` 면 빌드에서 빠집니다 (임시 저장) |

---

## 5. 자동 발행은 이렇게 돌아갑니다

```
[커밋 push]  또는  [inbox/ 파일 push]  또는  [다른 저장소의 dispatch]
        ↓
Auto Post  (auto-post.yml)
  1. 자료 수집 (GitHub API 로 커밋/패치, 또는 메모 파일)
  2. 건너뛸지 판단 (오타·사소한 커밋·이미 발행한 커밋)
  3. 글 생성 (Gemini, 실패하면 규칙 기반 초안)
  4. posts/ 에 저장 → 커밋 → push
        ↓
Build and Deploy (_pages.yml)  ⇒ 비밀값 검사 → build.py → dist/ → Pages
```

워크플로 파일이 셋인 이유가 있습니다. **GitHub 은 `GITHUB_TOKEN` 으로 만든 커밋이 다른 워크플로의 `push` 이벤트를 깨우지 못하게 막습니다.** 그래서 Auto Post 가 글을 커밋한 뒤에는 `Deploy` 가 저절로 돌지 않습니다. 그렇다고 토큰을 하나 더 만들 필요는 없어서, Auto Post 가 `_pages.yml` 을 직접 불러 배포까지 끝내도록 했습니다.

| 파일 | 역할 |
| --- | --- |
| `.github/workflows/_pages.yml` | 빌드 + 배포 (재사용) |
| `.github/workflows/deploy.yml` | 직접 push 했을 때 배포 |
| `.github/workflows/auto-post.yml` | 글 생성 → 커밋 → 배포 |

---

## 6. 자주 막히는 곳

**사이트가 404 입니다.**
`Settings → Pages → Source` 가 **GitHub Actions** 인지, 저장소 이름이 정확히 `mingging27.github.io` 인지, **Public** 인지 확인합니다. 첫 배포는 1~2분 걸립니다. Actions 탭에서 `Deploy` 실행이 초록 체크인지도 봅니다.

**Auto Post 가 빨간 X 로 끝납니다.**
Actions → 해당 실행 → **post** 잡 → 로그 맨 아래 `! 실패: ...` 줄을 봅니다.
- `403` 이면 1-4 의 Workflow permissions 가 **Read and write** 인지 확인합니다.
- `HTTP 404` 는 커밋을 못 찾은 경우입니다. `repo` 는 `owner/repo` 형식인지, 비공개 저장소는 아닌지 봅니다(비공개면 블로그 토큰에 그 저장소 권한이 없어 요약만으로 글을 씁니다).
- `429` 는 Gemini 무료 한도입니다. 잠시 뒤 다시 돌리거나, 그대로 두면 규칙 기반 초안이 발행됩니다.

**실행했는데 새 글이 없습니다.**
로그에 `건너뜀: ...` 이 찍혀 있습니다. 이미 발행한 커밋, 사소한 커밋, 변경 4줄 미만, 락 파일만 바뀐 커밋은 일부러 건너뜁니다. 그래도 만들고 싶으면 `mode` 와 `memo` 를 직접 넣어 실행하세요.

**AI 글이 마음에 안 듭니다.**
`posts/` 의 파일을 직접 고치면 됩니다. 자동 발행은 이미 있는 글을 다시 만들지 않으므로 수정한 내용이 유지됩니다. 잠시 숨기려면 frontmatter 에 `draft: true`.

**브랜치 이름이 `master` 입니다.**
`deploy.yml`, `auto-post.yml` 의 `branches: [main]` 을 `[master]` 로 바꾸거나, `Settings → General → Default branch` 에서 이름을 바꿉니다.

**스타일이 하나도 안 먹습니다.**
`dist/` 가 아니라 저장소 루트를 Pages 가 서빙하고 있을 수 있습니다. Source 가 **GitHub Actions** 인지 확인하세요.

**`Auto Post` 가 Actions 목록에 없습니다.**
`Settings → Actions → General` 에서 **Allow all actions and reusable workflows** 를 고르고, `.github/workflows/auto-post.yml` 이 실제로 올라갔는지 확인합니다.

---

## 7. 비용

- **GitHub Pages**: 공개 저장소는 무료. 소프트 한도는 사이트 1GB, 월 100GB 트래픽.
- **GitHub Actions**: 공개 저장소는 표준 러너 무료(과금 대상 아님). 비공개로 바꾸면 월 2,000분 한도.
- **Gemini API**: 무료 등급이 있고 분당·일일 요청 한도가 있습니다. 이 블로그는 하루 몇 번 호출 수준이라 한도에 거의 닿지 않습니다.
- 빌드 자체는 파이썬 패키지 3개만 쓰고 10초 안쪽이라, 어떤 유료 서비스도 필요 없습니다.

---

## 8. 보안

- 키는 **GitHub Secrets** 에만 둡니다. `.env` 는 `.gitignore` 에 들어 있어 커밋되지 않습니다.
- 빌드할 때마다 `scripts/check_no_secrets.py` 가 저장소 전체를 훑어 API 키·토큰·개인 키처럼 보이는 문자열이 있으면 배포를 멈춥니다.
- `inbox/` 에 넣기 전에 개인정보(전화번호, 주소, 실명, 계정, 사내 URL)가 없는지 한 번 보세요. 글은 공개됩니다.
- 자동 발행 글은 공개 저장소에 바로 올라갑니다. 민감한 내용이 섞일 것 같으면 `dry_run: true` 로 먼저 확인하세요.

---

## 9. 직접 고치기

| 하고 싶은 것 | 고칠 곳 |
| --- | --- |
| 블로그 이름·소개·주소 | `site.json` |
| 색·글꼴·간격 | `static/style.css` 맨 위 변수 |
| 검색·테마 토글·복사 버튼 | `static/app.js` |
| 페이지 구조 | `build.py` (템플릿은 `SHELL`, 글 목록은 `build_index`) |
| AI 문체 규칙 | `scripts/auto_post.py` 의 `SYSTEM_PROMPT` |
| 건너뛰기 규칙 | `scripts/auto_post.py` 의 `SKIP_MESSAGE_PATTERNS` |

로컬에서 미리 보기:

```bash
pip install -r requirements.txt
python3 build.py
python3 -m http.server -d dist 8000   # http://localhost:8000
```

자동 발행만 따로 시험:

```bash
# API 키 없이 규칙 기반 결과 확인
python3 scripts/auto_post.py --mode deep-dive --memo-file 메모.txt --dry-run --no-ai

# 커밋으로 글 만들기 (파일을 쓰지 않고 확인만)
python3 scripts/auto_post.py --repo mingging27/campus-alert-bot --sha <커밋SHA> --dry-run
```

---

## 10. 폴더 구조

```
auto-tech-blog/
├── build.py                  # 정적 사이트 생성기 (posts → dist)
├── site.json                 # 블로그 이름·소개·주소
├── requirements.txt          # markdown, pygments, pyyaml
├── posts/                    # 글 (.md)
├── inbox/                    # 메모를 던져 두는 곳 (archive/ 에 원본 보관)
├── static/                   # style.css, app.js
├── scripts/
│   ├── auto_post.py          # 글 생성 (4가지 스타일, inbox 처리)
│   └── check_no_secrets.py   # 비밀값 검사
├── templates/
│   └── send-to-blog.yml      # 다른 저장소에 붙이는 워크플로
└── .github/workflows/
    ├── _pages.yml            # 빌드 + 배포
    ├── deploy.yml            # push 시 배포
    └── auto-post.yml         # 글 생성 → 커밋 → 배포
```
