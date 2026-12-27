# mingging27.log — AI 자동 발행 기술 블로그

커밋 기록이나 메모를 글로 정리하여 GitHub Pages에 발행하는 정적 블로그이다. 별도의 서버, 유료 호스팅, 데이터베이스를 사용하지 않는다.

- 정적 사이트: `build.py` (Python) → `dist/` → GitHub Pages
- 글감 4가지: **커밋·에러 기록**, **AI 대화 Q&A**, **프로젝트 소개**, **자동화 파이프라인**
- 발행 방법 4가지: `.md` 추가 / Actions 수동 실행 / 다른 저장소에서 자동 전송 / `inbox/` 파일 추가
- 비용: **0원** (공개 저장소 기준)

> **현재 배포 상태 (2026-12-11)**: <https://mingging27.github.io>
>
> `.github/workflows` 파일 3개를 업로드하지 못하여(푸시에 사용한 GitHub 앱의 `workflows` 권한 부재) **`gh-pages` 브랜치에 빌드 결과를 업로드하는 방식**으로 배포한다.
> 글을 추가한 후 `python3 build.py`를 실행하고 `dist/`를 `gh-pages`에 푸시해야 사이트에 반영된다.
> 아래 3)·4) 단계를 적용하고 워크플로 파일을 업로드하면 커밋 시 자동으로 배포된다.

---

## 1. 초기 설치

### 1) 저장소 생성

1. <https://github.com/new>에 접속한다.
2. **Repository name**에 `mingging27.github.io`를 입력한다. (사이트 주소가 저장소 이름으로 결정된다.)
3. **Public**을 선택한다. (Pages 무료 사용 조건)
4. **Add a README file**은 선택하지 않는다.
5. **Create repository**를 선택한다.

### 2) 파일 업로드

이 폴더(`auto-tech-blog/`)의 내용을 다음 중 한 가지 방법으로 업로드한다.

**A. git 명령 (권장)**

```bash
cd auto-tech-blog
git init -b main
git add .
git commit -m "init: 블로그"
git remote add origin https://github.com/mingging27/mingging27.github.io.git
git push -u origin main
```

**B. 웹 업로드**

저장소 페이지의 **Add file** → **Upload files**에 폴더 전체를 끌어다 놓는다. macOS에서는 Finder에서 `⌘ + Shift + .`를 눌러야 `.github` 등 숨김 폴더가 표시된다.
업로드 후 **`.github/workflows/`의 파일 3개가 포함되었는지** 확인한다. 누락되면 자동화가 동작하지 않는다.

### 3) Pages 활성화

1. 저장소의 **Settings** → **Pages**로 이동한다.
2. **Build and deployment**의 **Source**를 **GitHub Actions**로 변경한다. (기본값: `Deploy from a branch`)

### 4) Actions 권한 변경 (자동 발행 시 필수)

1. **Settings** → **Actions** → **General**로 이동한다.
2. **Workflow permissions**에서 **Read and write permissions**를 선택하고 **Save**를 누른다.

권한을 변경하지 않으면 자동 발행 워크플로가 글을 커밋하는 시점에 `403` 오류로 중단된다.

### 5) Gemini 키 등록 (선택)

키가 없으면 AI 대신 **규칙 기반 초안**(메모를 글 구조에 맞춰 배치한 글)을 생성한다.

1. <https://aistudio.google.com/apikey>에서 **Create API key**로 키를 생성한다.
2. 저장소의 **Settings** → **Secrets and variables** → **Actions** → **New repository secret**으로 이동한다.
3. **Name**에 `GEMINI_API_KEY`, **Secret**에 생성한 키를 입력하고 **Add secret**을 선택한다.

무료 등급에는 분당·일일 요청 한도가 있다. 한도를 초과하면 로그에 `429`가 기록되고, 해당 회차는 규칙 기반 초안으로 대체된다.

### 6) 첫 배포

1. **Actions** 탭에서 **Deploy**를 선택하고 **Run workflow**를 실행한다.
2. 1~2분 후 `https://mingging27.github.io`에 접속하여 글 목록을 확인한다.

---

## 2. 글 발행 방법

| 방법 | 입력 | 위치 |
| --- | --- | --- |
| 직접 작성 | `posts/`에 `.md` 파일 추가 | 편집기 |
| 수동 실행 | 짧은 메모 또는 저장소 + 커밋 SHA | Actions → Auto Post → Run workflow |
| 다른 저장소에서 자동 전송 | 프로젝트 push | 해당 저장소에 `send-to-blog.yml` 설치 |
| 받은편지함 | `.md` / `.txt` 파일 | `inbox/`에 추가 후 push |

### 방법 1 — 마크다운 직접 작성

`posts/2026-12-20-글-주소.md` 형식으로 파일을 생성하고 상단에 다음 형식을 작성한다.

```markdown
---
title: 글 제목
date: 2026-12-20 21:00:00
summary: 목록에 보일 한 줄 요약.
tags: [ESP32, 트러블슈팅]
---

본문...
```

push하면 `Deploy` 워크플로가 실행되어 약 10초 후 반영된다.

### 방법 2 — Actions 수동 실행

**Actions** → **Auto Post** → **Run workflow**에서 다음 항목을 입력한다.

| 입력 | 설명 |
| --- | --- |
| `mode` | 글 스타일, `auto` 선택 시 내용에 따라 자동 결정 |
| `memo` | 짧은 메모 (한 줄 입력, 긴 글은 `inbox/` 사용) |
| `memo_file` | 저장소 내 메모 파일 경로 (예: `inbox/qna-ble.txt`) |
| `repo` + `sha` | 커밋 기록 기반 글 생성 시 입력 (예: `mingging27/esp32-s3-mini-pet` + 커밋 해시) |
| `project` | 글에 표시할 프로젝트 이름 |
| `dry_run` | `true` 설정 시 커밋 없이 로그에 결과만 출력 |

최초 실행 시 `dry_run: true`로 결과를 확인한 후 `false`로 다시 실행하는 것을 권장한다. 결과는 Actions 로그의 `===== dry-run: ... =====` 아래에 출력된다.

### 방법 3 — 다른 저장소에서 자동 전송

1. 토큰을 생성한다: **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**
   - **Repository access**: `Only select repositories` → 블로그 저장소만 선택
   - **Permissions** → **Repository permissions** → **Contents**: `Read and write`
2. 토큰을 복사한다. (창을 닫으면 다시 확인할 수 없다.)
3. **프로젝트 저장소** → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**에서 Name에 `BLOG_PAT`, Secret에 토큰을 등록한다.
4. `templates/send-to-blog.yml`을 프로젝트 저장소의 `.github/workflows/send-to-blog.yml`로 복사하여 push한다.

이후 해당 프로젝트에 push할 때마다 커밋 메시지와 변경 요약이 블로그로 전달되어 글이 생성·발행된다.
`typo`, `오타`, `wip`, `chore(deps)`, 변경 4줄 미만 커밋은 자동으로 제외된다. 특정 커밋을 제외하려면 커밋 메시지에 `[skip blog]`를 포함한다.

### 방법 4 — 받은편지함 (`inbox/`)

AI 대화 내용을 파일로 저장하여 `inbox/`에 추가하고 push하면 글로 정리되며, 원본은 `inbox/archive/`로 이동한다.

```bash
# 예: AI 대화 저장
pbpaste > inbox/qna-ble-ams.txt     # macOS
git add inbox && git commit -m "memo: ble ams" && git push
```

파일 이름의 접두어에 따라 스타일이 결정된다.

| 파일 이름 | 스타일 | 결과 태그 |
| --- | --- | --- |
| `qna-*.txt`, `qa-*.txt`, `deep-*.txt` | deep-dive | `#딥다이브` `#Q&A` |
| `project-*.md`, `readme-*.md` | project-intro | `#프로젝트` |
| `auto-*.txt`, `automation-*.txt` | automation | `#자동화` |
| `fix-*.txt`, `log-*.txt` | troubleshooting | (AI가 결정) |

파일 상단에 스타일을 직접 지정할 수도 있다.

```
mode: deep-dive
project: esp32-s3-pet
```

---

## 3. 글 스타일

| mode | 입력 자료 | 글 구조 |
| --- | --- | --- |
| `troubleshooting` | 커밋, 에러 로그, 수정 과정 | 문제 → 원인 → 해결 → (남은 것) |
| `deep-dive` | AI 대화, 교안 외 개념 질문 | 질문 → 핵심 답변 → 실무·보안 맥락 |
| `project-intro` | README, 기획서 | 왜 만들었나 → 핵심 구조 → 기술 스택 → 설계에서 신경 쓴 것 |
| `automation` | 워크플로 파일, 자동화 메모 | 만든 이유 → 자동화 흐름(트리거 → 처리 → 결과) → 비용·주의점 |

네 스타일 모두 과장된 문장, 이모지, 인사말을 사용하지 않도록 프롬프트에 고정하였다. 자료에 없는 내용은 작성하지 않으며, 확인할 수 없는 부분은 "확인하지 못했다"로 표기한다.

메모에 다음 표시를 포함하면 규칙 기반 초안에도 해당 구조가 적용된다.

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
| `date` | O | 정렬·표시 기준 (KST) |
| `summary` | | 목록과 RSS 설명, 미입력 시 본문 앞부분 사용 |
| `tags` | | `#태그` 표시 및 태그 페이지 생성 |
| `mode` | | 글 스타일 (표시용) |
| `ai_assisted` | | `true` 설정 시 글 하단에 "자동 정리" 안내 표시 |
| `project` | | 프로젝트 이름 표시 |
| `source_repo` / `source_commit` | | 글 하단에 출처 커밋 링크 표시 |
| `draft` | | `true` 설정 시 빌드에서 제외 (임시 저장) |

---

## 5. 자동 발행 흐름

```
[커밋 push]  또는  [inbox/ 파일 push]  또는  [다른 저장소의 dispatch]
        ↓
Auto Post  (auto-post.yml)
  1. 자료 수집 (GitHub API로 커밋/패치, 또는 메모 파일)
  2. 발행 여부 판단 (오타·사소한 커밋·이미 발행한 커밋 제외)
  3. 글 생성 (Gemini, 실패 시 규칙 기반 초안)
  4. posts/에 저장 → 커밋 → push
        ↓
Build and Deploy (_pages.yml)  ⇒ 비밀값 검사 → build.py → dist/ → Pages
```

GitHub은 `GITHUB_TOKEN`으로 생성한 커밋이 다른 워크플로의 `push` 이벤트를 실행하지 못하도록 제한한다. 따라서 Auto Post가 글을 커밋해도 `Deploy`는 실행되지 않으므로, Auto Post가 `_pages.yml`을 직접 호출하여 배포까지 완료한다.

| 파일 | 역할 |
| --- | --- |
| `.github/workflows/_pages.yml` | 빌드 + 배포 (재사용) |
| `.github/workflows/deploy.yml` | 직접 push 시 배포 |
| `.github/workflows/auto-post.yml` | 글 생성 → 커밋 → 배포 |

---

## 6. 문제 해결

**사이트가 404로 표시되는 경우**
`Settings → Pages → Source`가 **GitHub Actions**인지, 저장소 이름이 `mingging27.github.io`인지, **Public**인지 확인한다. 첫 배포에는 1~2분이 소요되며, Actions 탭에서 `Deploy`의 성공 여부를 확인한다.

**Auto Post가 실패하는 경우**
Actions → 해당 실행 → **post** 잡 → 로그 하단의 `! 실패: ...` 줄을 확인한다.
- `403`: 1-4의 Workflow permissions가 **Read and write**인지 확인한다.
- `HTTP 404`: 커밋을 찾지 못한 경우이다. `repo`가 `owner/repo` 형식인지, 비공개 저장소인지 확인한다. (비공개 저장소는 블로그 토큰에 권한이 없어 요약만으로 글을 작성한다.)
- `429`: Gemini 무료 한도를 초과한 경우이다. 잠시 후 다시 실행하며, 재실행하지 않으면 규칙 기반 초안이 발행된다.

**새 글이 생성되지 않는 경우**
로그의 `건너뜀: ...`을 확인한다. 이미 발행한 커밋, 사소한 커밋, 변경 4줄 미만, 락 파일만 변경된 커밋은 제외된다. 발행이 필요하면 `mode`와 `memo`를 직접 입력하여 실행한다.

**AI가 작성한 글을 수정하는 경우**
`posts/`의 파일을 직접 수정한다. 자동 발행은 기존 글을 다시 생성하지 않으므로 수정 내용이 유지된다. 글을 숨기려면 frontmatter에 `draft: true`를 추가한다.

**기본 브랜치가 `master`인 경우**
`deploy.yml`, `auto-post.yml`의 `branches: [main]`을 `[master]`로 변경하거나, `Settings → General → Default branch`에서 이름을 변경한다.

**스타일이 적용되지 않는 경우**
Pages가 `dist/`가 아닌 저장소 루트를 제공하고 있을 수 있으므로, Source가 **GitHub Actions**인지 확인한다.

**Actions 목록에 `Auto Post`가 없는 경우**
`Settings → Actions → General`에서 **Allow all actions and reusable workflows**를 선택하고, `.github/workflows/auto-post.yml`의 업로드 여부를 확인한다.

---

## 7. 비용

- **GitHub Pages**: 공개 저장소 무료 (소프트 한도: 사이트 1GB, 월 트래픽 100GB)
- **GitHub Actions**: 공개 저장소 표준 러너 무료, 비공개 전환 시 월 2,000분 한도
- **Gemini API**: 무료 등급 사용, 분당·일일 요청 한도 적용

---

## 8. 보안

- 키는 **GitHub Secrets**에만 저장하며, `.env`는 `.gitignore`로 제외한다.
- 빌드 시 `scripts/check_no_secrets.py`가 저장소 전체를 검사하여 API 키·토큰·개인 키로 의심되는 문자열이 있으면 배포를 중단한다.
- 글은 공개되므로 `inbox/`에 추가하기 전에 개인정보(전화번호, 주소, 실명, 계정, 사내 URL)의 포함 여부를 확인한다.
- 민감한 내용이 포함될 가능성이 있으면 `dry_run: true`로 먼저 확인한다.

---

## 9. 사용자 설정

| 변경 항목 | 위치 |
| --- | --- |
| 블로그 이름·소개·주소 | `site.json` |
| 색·글꼴·간격 | `static/style.css` 상단 변수 |
| 검색·테마 토글·복사 버튼 | `static/app.js` |
| 페이지 구조 | `build.py` (템플릿은 `SHELL`, 글 목록은 `build_index`) |
| AI 문체 규칙 | `scripts/auto_post.py`의 `SYSTEM_PROMPT` |
| 발행 제외 규칙 | `scripts/auto_post.py`의 `SKIP_MESSAGE_PATTERNS` |

로컬 미리보기:

```bash
pip install -r requirements.txt
python3 build.py
python3 -m http.server -d dist 8000   # http://localhost:8000
```

자동 발행 테스트:

```bash
# API 키 없이 규칙 기반 결과 확인
python3 scripts/auto_post.py --mode deep-dive --memo-file 메모.txt --dry-run --no-ai

# 커밋 기반 글 생성 결과 확인 (파일 미생성)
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
├── inbox/                    # 메모 입력 폴더 (archive/에 원본 보관)
├── static/                   # style.css, app.js
├── scripts/
│   ├── auto_post.py          # 글 생성 (4가지 스타일, inbox 처리)
│   └── check_no_secrets.py   # 비밀값 검사
├── templates/
│   └── send-to-blog.yml      # 다른 저장소에 설치하는 워크플로
└── .github/workflows/
    ├── _pages.yml            # 빌드 + 배포
    ├── deploy.yml            # push 시 배포
    └── auto-post.yml         # 글 생성 → 커밋 → 배포
```
