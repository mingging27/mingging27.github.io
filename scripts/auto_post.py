#!/usr/bin/env python3
"""커밋 기록이나 메모를 블로그 글로 바꿔 posts/ 에 저장합니다.

두 가지 글 스타일을 지원합니다.
  troubleshooting  코드·커밋에서 나온 문제 → 원인 → 해결 기록
  deep-dive        AI에게 물어본 것, 교안 밖 개념 정리 (질문 → 핵심 답변 → 맥락)

사용 예 (로컬):
  # 메모 한 줄로 글 만들기 (초안만 확인)
  python3 scripts/auto_post.py --mode deep-dive --memo-file memo.txt --dry-run

  # 저장소 커밋으로 글 만들기
  python3 scripts/auto_post.py --mode troubleshooting \
      --repo mingging27/esp32-s3-mini-pet --sha <commit sha> --project esp32-s3-mini-pet

  # inbox/ 에 넣어 둔 메모 파일 전부 처리
  python3 scripts/auto_post.py --inbox

API 키가 없거나 호출이 실패하면 규칙 기반 초안으로 대체합니다(--no-ai 로 강제 가능).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
INBOX_DIR = ROOT / "inbox"
ARCHIVE_DIR = INBOX_DIR / "archive"

KST = timezone(timedelta(hours=9))
DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

MODES = ("auto", "troubleshooting", "deep-dive", "project-intro", "automation")

# 너무 사소한 커밋은 글로 만들지 않습니다.
SKIP_MESSAGE_PATTERNS = [
    r"\[skip[\s_-]?blog\]",
    r"\[skip[\s_-]?ci\]",
    r"^\s*(fix\s*)?typo\b",
    r"^\s*오타",
    r"^\s*wip\s*$",
    r"^\s*merge (pull request|branch|remote-tracking)",
    r"^\s*(chore|docs|style)\s*(\([^)]*\))?\s*:\s*(typo|format|lint|bump|revert)",
    r"^\s*(chore\(deps\)|dependabot)",
    r"^\s*initial commit\s*$",
]
SKIP_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "Gemfile.lock",
    "Cargo.lock",
    "go.sum",
}

MIN_CHANGED_LINES = 4  # 주석 한 줄 고친 커밋은 건너뜁니다


# ---------------------------------------------------------------- 공통


def log(message: str) -> None:
    print(message, flush=True)


def warn(message: str) -> None:
    print(f"! {message}", file=sys.stderr, flush=True)


def set_output(**values) -> None:
    """GitHub Actions 잡 출력."""
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as fh:
        for key, value in values.items():
            text = str(value).replace("\n", " ")
            fh.write(f"{key}={text}\n")


def http_json(url: str, *, method: str = "GET", headers: dict | None = None, payload: dict | None = None,
              timeout: int = 40) -> dict:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"HTTP {exc.code} {url.split('?')[0]} — {detail}") from exc


def today_kst() -> datetime:
    return datetime.now(KST)


# ---------------------------------------------------------------- 입력 수집


def event_inputs() -> dict:
    """workflow_dispatch / repository_dispatch 이벤트에서 입력을 꺼냅니다."""
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not Path(path).exists():
        return {}
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    name = event.get("event_name") or os.environ.get("GITHUB_EVENT_NAME", "")
    if name == "repository_dispatch":
        return dict(event.get("client_payload") or {})
    return dict(event.get("inputs") or {})


def fetch_commit(repo: str, sha: str) -> dict:
    """GitHub API 로 커밋 메타데이터와 변경 요약을 가져옵니다."""
    token = os.environ.get("BLOG_PAT") or os.environ.get("GITHUB_TOKEN") or ""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "auto-tech-blog",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return http_json(f"https://api.github.com/repos/{repo}/commits/{sha}", headers=headers)


def summarize_commit(commit: dict, *, max_files: int = 12, max_patch_chars: int = 5000) -> dict:
    info = commit.get("commit") or {}
    files = commit.get("files") or []
    additions = sum(f.get("additions", 0) for f in files)
    deletions = sum(f.get("deletions", 0) for f in files)
    file_lines = []
    for item in files[:max_files]:
        file_lines.append(
            f"- {item.get('filename')} ({item.get('status', 'modified')}, +{item.get('additions', 0)} -{item.get('deletions', 0)})"
        )
    if len(files) > max_files:
        file_lines.append(f"- … 외 {len(files) - max_files}개 파일")

    patch_chunks: list[str] = []
    budget = max_patch_chars
    for item in files:
        patch = item.get("patch")
        if not patch or budget <= 0:
            continue
        chunk = f"--- {item.get('filename')}\n{patch}"
        if len(chunk) > budget:
            chunk = chunk[:budget]
        patch_chunks.append(chunk)
        budget -= len(chunk)

    return {
        "message": (info.get("message") or "").strip(),
        "author": (info.get("author") or {}).get("name") or (commit.get("author") or {}).get("login") or "",
        "sha": commit.get("sha", ""),
        "html_url": commit.get("html_url", ""),
        "files": files,
        "files_summary": "\n".join(file_lines),
        "additions": additions,
        "deletions": deletions,
        "patch": "\n\n".join(patch_chunks),
    }


# ---------------------------------------------------------------- 건너뛸지 판단


def already_published(sha: str) -> bool:
    if not sha:
        return False
    needle = sha.lower()
    for path in POSTS_DIR.glob("*.md"):
        head = path.read_text(encoding="utf-8")[:1200].lower()
        if "source_commit" in head and needle[:12] in head:
            return True
    return False


def skip_reason(*, message: str, files: list[dict], memo: str, sha: str, force: bool) -> str | None:
    if force:
        return None
    if sha and already_published(sha):
        return f"이미 발행한 커밋입니다 ({sha[:7]})"
    subject = (message or "").strip().splitlines()[0] if message else ""
    for pattern in SKIP_MESSAGE_PATTERNS:
        if subject and re.search(pattern, subject, re.IGNORECASE):
            return f"사소한 커밋으로 판단해 건너뜁니다: {subject[:60]}"
    if files and not (memo or "").strip():
        names = {f.get("filename", "") for f in files}
        if names and names <= SKIP_FILES:
            return "락 파일만 바뀐 커밋입니다"
        changed = sum(f.get("additions", 0) + f.get("deletions", 0) for f in files)
        if changed and changed < MIN_CHANGED_LINES:
            return f"변경량이 적습니다 ({changed}줄)"
    return None


# ---------------------------------------------------------------- Gemini


SYSTEM_PROMPT = """너는 한국어 기술 블로그의 편집자다. 개발자가 남긴 커밋 기록이나 메모를 읽고,
그 사람이 나중에 다시 읽을 관찰 일지로 정리한다.

문체:
- 담백한 평서문. 자랑, 감탄, 과장, 광고 문구를 쓰지 않는다. ("완벽하게", "엄청난", "드디어", "무려" 금지)
- 이모지, 느낌표 연발, "안녕하세요", "여러분" 같은 인사말 금지.
- 1인칭은 "~했다"로 짧게 끊는다. 문장은 대체로 40자 안팎.
- 확인되지 않은 것을 만들지 않는다. 로그·커밋·메모에 없는 원인, 수치, 라이브러리 이름을 지어내지 않는다.
  추정이면 "추정"이라고 밝힌다. 모르는 부분은 "확인하지 못했다"고 쓴다.
- 실명, 학교명, 전화번호, 주소, 계정 아이디, 내부 URL, API 키, 토큰을 절대 넣지 않는다.
  키처럼 보이는 문자열은 [REDACTED] 로 바꾼다.
- 코드는 문제를 보여 주는 최소 조각만 넣는다. 코드 블록 하나는 40줄을 넘기지 않는다.

구조 — troubleshooting:
## 문제
## 원인
## 해결
(필요하면) ## 남은 것

구조 — deep-dive (교안 밖 개념, AI에게 물어본 것):
## 질문
## 핵심 답변
## 실무·보안 맥락
(필요하면) ## 더 볼 것

구조 — project-intro (README·기획서로 쓰는 프로젝트 소개):
## 왜 만들었나
## 핵심 구조
## 기술 스택
## 설계에서 신경 쓴 것
(필요하면) ## 지금 상태와 다음 단계
자랑하지 않는다. 무엇을 만들었고 어떤 판단을 했는지만 적는다. 완성도를 과장하지 않고,
아직 안 된 것은 안 됐다고 쓴다.

구조 — automation (자동화 파이프라인 기록):
## 만든 이유
## 자동화 흐름
트리거 → 처리 → 결과 순서로, 무엇이 언제 어떤 조건에 돌아가 무엇을 남기는지 적는다.
## 비용·주의점
무료 한도, 실행 시간, 실패했을 때 조용히 넘어가는지, 되돌리는 방법을 적는다.
자동화를 자랑하지 않는다. 사람이 개입해야 하는 지점을 숨기지 않는다.

그 밖의 규칙:
- body 는 마크다운 본문만. frontmatter(---)를 넣지 않는다. 제목을 body 에 반복하지 않는다.
- 소제목은 ## 와 ### 만 쓴다. 문서 전체를 감싸는 # 제목은 쓰지 않는다.
- summary 는 한 문장, 120자 이내, 결론부터.
- tags 는 한국어 명사 2~4개. # 없이. 너무 일반적인 단어("개발", "공부")는 피한다.
- slug 는 영문 소문자·숫자·하이픈만, 5단어 이내.
- 확실하지 않은 내용은 문단을 늘리지 말고 한 줄로 남긴다."""

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title": {"type": "STRING"},
        "slug": {"type": "STRING"},
        "summary": {"type": "STRING"},
        "tags": {"type": "ARRAY", "items": {"type": "STRING"}},
        "body": {"type": "STRING"},
    },
    "required": ["title", "slug", "summary", "tags", "body"],
}


class GeminiError(RuntimeError):
    pass


def build_prompt(*, mode: str, memo: str, commit: dict | None, project: str, date_str: str) -> str:
    styles = {
        "deep-dive": "deep-dive — 질문 → 핵심 답변 → 실무·보안 맥락. 교안이나 수업에서 다루지 않은 부분을 정리하는 글이다.",
        "project-intro": (
            "project-intro — 저장소 README나 기획서를 읽고 프로젝트 소개 글로 정리한다. "
            "왜 만들었나 → 핵심 구조와 기술 스택 → 설계에서 신경 쓴 것 순서. "
            "README 에 적힌 사실만 쓰고, 없는 기능이나 성과를 만들지 않는다. 자랑하는 문장은 쓰지 않는다."
        ),
        "troubleshooting": "troubleshooting — 문제 → 원인 → 해결. 실제로 겪은 것과 확인한 것만 쓴다.",
        "automation": (
            "automation — 자동화 파이프라인 기록. 만든 이유 → 자동화 흐름(트리거 → 처리 → 결과) → 비용·주의점 순서. "
            "무엇이 언제 돌고 무엇을 남기는지, 실패하면 어떻게 되는지까지 적는다. 실제로 돌려 본 것만 쓰고 효과를 부풀리지 않는다."
        ),
    }
    style = styles.get(mode, styles["troubleshooting"])
    parts = [
        f"글 스타일: {style}",
        f"작성 날짜: {date_str}",
    ]
    if project:
        parts.append(f"프로젝트: {project}")
    if commit:
        parts.append(
            "\n[커밋 기록]\n"
            f"저장소: {commit.get('repo', '')}\n"
            f"커밋: {commit.get('sha', '')[:10]}\n"
            f"메시지:\n{commit.get('message', '')}\n\n"
            f"변경 요약: 파일 {len(commit.get('files', []))}개, +{commit.get('additions', 0)} -{commit.get('deletions', 0)}\n"
            f"{commit.get('files_summary', '')}\n\n"
            f"패치 일부:\n{commit.get('patch', '') or '(패치 없음)'}"
        )
    if memo.strip():
        parts.append(f"\n[메모 / 대화 원문]\n{memo.strip()}")
    if not commit and not memo.strip():
        raise SystemExit("커밋도 메모도 없습니다. --memo, --memo-file, --repo/--sha 중 하나가 필요합니다.")
    parts.append(
        "\n위 자료만 근거로 글을 써라. 자료에 없는 내용은 쓰지 마라. "
        "메모가 질문과 답변 형태면 질문을 살려서 정리하고, 커밋만 있으면 무엇이 문제였고 무엇을 바꿨는지 중심으로 정리해라."
    )
    return "\n".join(parts)


def gemini_generate(*, mode: str, prompt: str, model: str, api_key: str) -> dict:
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "topP": 0.9,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json",
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    url = GEMINI_ENDPOINT.format(model=model)
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}

    last_error = ""
    for attempt in range(3):
        try:
            data = http_json(url, method="POST", headers=headers, payload=payload, timeout=90)
            break
        except RuntimeError as exc:  # HTTP 오류
            last_error = str(exc)
            retryable = any(code in last_error for code in ("HTTP 429", "HTTP 500", "HTTP 503", "HTTP 504"))
            if not retryable or attempt == 2:
                raise GeminiError(last_error) from exc
            time.sleep(3 * (attempt + 1))
    else:  # pragma: no cover
        raise GeminiError(last_error or "Gemini 호출 실패")

    candidates = data.get("candidates") or []
    if not candidates:
        raise GeminiError(f"응답에 candidates 가 없습니다: {str(data)[:300]}")
    texts = [
        part.get("text", "")
        for part in (candidates[0].get("content") or {}).get("parts", [])
        if part.get("text")
    ]
    raw = "".join(texts).strip()
    if not raw:
        finish = candidates[0].get("finishReason")
        raise GeminiError(f"빈 응답 (finishReason={finish})")
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise GeminiError(f"JSON 파싱 실패: {exc} — {raw[:200]}") from exc


# ---------------------------------------------------------------- 규칙 기반 초안


SECTION_KEYS_TROUBLE = ["문제", "원인", "해결", "남은 것"]
SECTION_KEYS_DEEP = ["질문", "핵심 답변", "맥락", "실무 맥락", "보안 맥락", "정리", "더 볼 것"]


def strip_control_lines(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if re.match(r"^\s*(mode|tags?|제목|title|project)\s*[:=]", line, re.IGNORECASE):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def collect_sections(text: str, keys: list[str]) -> dict[str, str]:
    """`문제:`, `## 원인` 같은 표시를 기준으로 본문을 나눕니다."""
    pattern = re.compile(r"^\s*(?:#{1,6}\s*)?(" + "|".join(re.escape(k) for k in keys) + r")\s*[:：]?\s*(.*)$")
    found: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            current = match.group(1)
            rest = match.group(2).strip()
            found.setdefault(current, [])
            if rest:
                found[current].append(rest)
        elif current:
            found[current].append(line)
    return {k: "\n".join(v).strip() for k, v in found.items() if "\n".join(v).strip()}


def first_meaningful_line(text: str, limit: int = 70) -> str:
    for line in text.splitlines():
        line = line.strip().lstrip("#>-* ").strip()
        if len(line) >= 4:
            return line[:limit]
    return ""


def clean_subject(message: str) -> str:
    first = (message or "").strip().splitlines()[0] if message else ""
    first = re.sub(r"^(feat|fix|docs|chore|refactor|test|style|perf|build|ci|wip)(\([^)]*\))?!?:\s*", "", first,
                   flags=re.IGNORECASE)
    return first.strip()


# README·기획서에서 기술 이름을 직접 확인했을 때만 나열합니다(없는 스택을 만들지 않도록).
TECH_KEYWORDS = [
    "Python", "Flask", "FastAPI", "Django", "Node.js", "React", "Next.js", "TypeScript",
    "JavaScript", "Kotlin", "Swift", "Java", "Spring", "Arduino", "ESP32", "C++", "Rust",
    "SQLite", "PostgreSQL", "MySQL", "Redis", "Docker", "GitHub Actions", "AWS", "Firebase",
    "Cloudflare", "Streamlit", "Pygame", "OpenCV", "MQTT", "BLE", "Telegram Bot API",
]

TRIGGER_LABELS = [
    ("workflow_dispatch", "수동 실행(workflow_dispatch)"),
    ("repository_dispatch", "다른 저장소 이벤트(repository_dispatch)"),
    ("schedule", "정해진 시간(schedule)"),
    ("workflow_run", "다른 워크플로 종료(workflow_run)"),
    ("pull_request", "pull_request"),
    ("push", "push"),
]


def readme_sections(text: str) -> dict[str, str]:
    """마크다운 문서를 제목 단위로 나눕니다."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        match = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
        if match:
            current = match.group(1).strip()
            sections.setdefault(current, [])
        elif current:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def first_paragraph(text: str) -> str:
    """제목이 아닌 첫 문단."""
    blocks: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if blocks:
                break
            continue
        if stripped:
            blocks.append(stripped)
        elif blocks:
            break
    return "\n".join(blocks).strip()


def spec_draft(*, mode: str, memo: str, project: str, date_str: str) -> dict:
    """README·기획서·워크플로 파일에서 규칙적으로 뽑아낸 초안."""
    text = strip_control_lines(memo or "")
    # 워크플로 파일을 그대로 붙여 넣은 경우, `on:` 아래 YAML 은 트리거 확인에만 쓰고 본문에는 넣지 않습니다.
    yaml_start = re.search(r"^on:\s*$", text, re.MULTILINE)
    body_text = text[: yaml_start.start()].rstrip() if yaml_start else text
    sections = readme_sections(body_text)

    def grab(*keywords: str) -> str:
        for heading, content in sections.items():
            if any(re.search(k, heading, re.IGNORECASE) for k in keywords):
                if content.strip():
                    return content.strip()
        return ""

    title = ""
    for line in body_text.splitlines():
        match = re.match(r"^#\s+(.+?)\s*$", line)
        if match:
            title = match.group(1).strip()
            break
    title = title or first_meaningful_line(body_text) or f"{project or '프로젝트'} 정리 {date_str}"

    intro = grab(r"소개", r"개요", r"무엇", r"왜", r"배경", r"about", r"overview", r"목적") or first_paragraph(body_text)
    structure = grab(r"구조", r"아키텍처", r"설계", r"폴더", r"모듈", r"동작", r"흐름", r"step", r"단계")
    stack_section = grab(r"기술", r"스택", r"도구", r"tech", r"stack")
    found_tech = [
        name for name in TECH_KEYWORDS
        if re.search(rf"(?<![A-Za-z]){re.escape(name)}(?![A-Za-z])", body_text)
    ]
    points = grab(r"신경", r"포인트", r"원칙", r"중점", r"고민")

    blocks: list[str] = []

    def add(heading: str, body: str) -> None:
        if body.strip():
            blocks.append(f"## {heading}\n\n{body.strip()}\n")

    if mode == "automation":
        triggers = [label for token, label in TRIGGER_LABELS if re.search(rf"\b{re.escape(token)}\b", text)]
        steps = grab(r"처리", r"동작", r"단계", r"step", r"파이프라인", r"process") or structure
        result = grab(r"결과", r"출력", r"산출", r"저장", r"output", r"result")
        cost = grab(r"비용", r"주의", r"한도", r"제약", r"한계", r"cost", r"caveat")

        add("만든 이유", intro)
        flow = []
        if triggers:
            flow.append("- **트리거**: " + ", ".join(triggers))
        if steps:
            flow.append("**처리**\n\n" + steps)
        if result:
            flow.append("**결과**\n\n" + result)
        add("자동화 흐름", "\n\n".join(flow))
        add("비용·주의점", cost)
        blocks.append(
            "> 초안: 워크플로 파일과 메모에서 확인된 것만 옮겼습니다. 무료 한도·실행 시간·실패 시 동작은 직접 확인해 보완해 주세요.\n"
        )
        summary = (intro or title).splitlines()[0][:110]
        tags = ["자동화"] + ([project] if project else [])
        slug_base = "automation"
    else:
        stack_body = stack_section or "\n".join(f"- {name}" for name in found_tech)
        add("왜 만들었나", intro)
        add("핵심 구조", structure)
        add("기술 스택", stack_body)
        add("설계에서 신경 쓴 것", points)
        blocks.append(
            "> 초안: README 원문에서 정리했습니다. 빠진 판단이나 아직 안 된 부분은 직접 채워 주세요.\n"
        )
        summary = (intro or title).splitlines()[0][:110]
        tags = ["프로젝트"] + ([project] if project else [])
        slug_base = "project-intro"

    return {
        "title": title.strip(),
        "slug": slug_base,
        "summary": summary,
        "tags": tags,
        "body": "\n".join(blocks).strip() + "\n",
    }


def strip_qa_prefix(text: str) -> str:
    return re.sub(r"^\s*(?:Q|A|질문|답변|답)\s*[.:：)]\s*", "", text or "", flags=re.IGNORECASE).strip()


QA_QUESTION_RE = re.compile(r"^\s*(?:Q|질문)\s*[.:：)]\s*(.*)$", re.IGNORECASE)
QA_ANSWER_RE = re.compile(r"^\s*(?:A|답변|답)\s*[.:：)]\s*(.*)$", re.IGNORECASE)


def parse_qa(text: str) -> list[tuple[str, str]]:
    """AI 대화를 붙여넣은 텍스트에서 Q/A 쌍을 뽑습니다."""
    pairs: list[tuple[str, str]] = []
    question: str | None = None
    answer: list[str] = []
    in_answer = False
    for line in text.splitlines():
        q_match = QA_QUESTION_RE.match(line)
        a_match = QA_ANSWER_RE.match(line)
        if q_match:
            if question and answer:
                pairs.append((question, "\n".join(answer).strip()))
            question = strip_qa_prefix(q_match.group(1))
            answer = []
            in_answer = False
        elif a_match and question is not None:
            in_answer = True
            if strip_qa_prefix(a_match.group(1)):
                answer.append(strip_qa_prefix(a_match.group(1)))
        elif question is not None and in_answer and line.strip():
            answer.append(line.rstrip())
    if question and answer:
        pairs.append((question, "\n".join(answer).strip()))
    return pairs


def fallback_draft(*, mode: str, memo: str, commit: dict | None, project: str, date_str: str) -> dict:
    memo = strip_control_lines(memo or "")
    message = (commit or {}).get("message", "")

    if mode in ("project-intro", "automation"):
        return spec_draft(mode=mode, memo=memo, project=project, date_str=date_str)

    if mode == "deep-dive":
        sections = collect_sections(memo, SECTION_KEYS_DEEP)
        question = sections.get("질문") or ""
        answer = sections.get("핵심 답변") or sections.get("맥락") or sections.get("실무 맥락") or ""
        pairs = parse_qa(memo)

        if pairs and not (question and answer):
            first_q, first_a = pairs[0]
            title = first_q
            body = f"## 질문\n\n{first_q}\n\n## 핵심 답변\n\n{first_a}\n"
            if len(pairs) > 1:
                extra = "\n\n".join(f"### {q}\n\n{a}" for q, a in pairs[1:])
                body += f"\n## 이어서 확인한 것\n\n{extra}\n"
            body += "\n> 초안: 질문과 답변 원문을 옮겼습니다. 맥락과 출처는 직접 보완해 주세요.\n"
            summary = (first_a.splitlines()[0] if first_a else first_q)[:110]
        elif question and answer:
            title = question.splitlines()[0]
            body = f"## 질문\n\n{question}\n\n## 핵심 답변\n\n{answer}\n"
            if sections.get("더 볼 것"):
                body += f"\n## 더 볼 것\n\n{sections['더 볼 것']}\n"
            summary = answer.splitlines()[0][:110]
        else:
            title = strip_qa_prefix(first_meaningful_line(memo)) or f"{date_str} 딥다이브 메모"
            if memo:
                body = (
                    f"## 질문\n\n{title}\n\n## 핵심 답변\n\n{memo}\n\n"
                    "> 초안: 원문을 그대로 옮겼습니다. 핵심 답변과 맥락은 직접 다듬어 주세요.\n"
                )
            else:
                body = "## 질문\n\n## 핵심 답변\n\n"
            summary = title[:110]
        tags = ["딥다이브", "Q&A", project] if project else ["딥다이브", "Q&A"]
        slug_base = "deep-dive"
    else:
        subject = clean_subject(message)
        title = subject or clean_subject(first_meaningful_line(memo)) or f"{project or '개발'} 작업 기록 {date_str}"
        sections = collect_sections(memo, SECTION_KEYS_TROUBLE)
        if sections.get("문제") or sections.get("원인") or sections.get("해결"):
            body = ""
            for key in ("문제", "원인", "해결"):
                if sections.get(key):
                    body += f"## {key}\n\n{sections[key]}\n\n"
            if sections.get("남은 것"):
                body += f"## 남은 것\n\n{sections['남은 것']}\n"
        else:
            body = ""
            if message:
                body += f"## 무엇을 바꿨나\n\n{message}\n\n"
            if commit and commit.get("files_summary"):
                body += f"## 바뀐 파일\n\n{commit['files_summary']}\n\n"
            if memo:
                body += f"## 메모\n\n{memo}\n\n"
            body += (
                "> 초안: 커밋 기록과 메모만으로 정리했습니다. 원인과 해결은 직접 확인해서 보완해 주세요.\n"
            )
        summary_source = sections.get("문제") or sections.get("원인") or first_meaningful_line(memo) or subject
        summary = summary_source.splitlines()[0][:110]
        tags = ["개발일지"] + ([project] if project else [])
        slug_base = "devlog"

    return {
        "title": title.strip(),
        "slug": slug_base,
        "summary": summary,
        "tags": tags,
        "body": body.strip() + "\n",
    }


# ---------------------------------------------------------------- 마무리


def normalize_tags(tags: list[str], mode: str, project: str) -> list[str]:
    cleaned: list[str] = []
    for tag in tags or []:
        tag = str(tag).strip().lstrip("#").strip()
        if tag and tag not in cleaned and len(tag) <= 20:
            cleaned.append(tag)
    required = {
        "deep-dive": ("딥다이브", "Q&A"),
        "project-intro": ("프로젝트",),
        "automation": ("자동화",),
    }.get(mode, ())
    for tag in reversed(required):
        if tag not in cleaned:
            cleaned.insert(0, tag)
    if not cleaned:
        cleaned = ["개발일지"]
    return cleaned[:5]


def normalize_slug(raw: str, *, mode: str, date_str: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", (raw or "").lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)[:60].strip("-")
    if len(slug) < 3:
        slug = f"{'deep-dive' if mode == 'deep-dive' else 'devlog'}-{date_str}"
    return slug


def unique_path(slug: str, stamp: str, sha: str) -> Path:
    base = f"{stamp}-{slug}"
    candidate = POSTS_DIR / f"{base}.md"
    counter = 2
    while candidate.exists():
        # 같은 커밋이면 덮어쓰지 않고 건너뛰기 위해 호출부에서 already_published 로 먼저 거른다.
        candidate = POSTS_DIR / f"{base}-{counter}.md"
        counter += 1
    return candidate


def yaml_string(value: str) -> str:
    """frontmatter 문자열: 콜론·따옴표가 있어도 깨지지 않게."""
    if re.search(r"[:#\[\]{}&*!|>'\"%@`]", value) or value != value.strip():
        return json.dumps(value, ensure_ascii=False)
    return value


def compose_markdown(draft: dict, *, dt: datetime, mode: str, commit: dict | None, project: str) -> str:
    tags = ", ".join(yaml_string(t) for t in draft["tags"])
    lines = [
        "---",
        f"title: {yaml_string(draft['title'])}",
        f"date: {dt.strftime('%Y-%m-%d %H:%M:%S')}",
        f"summary: {yaml_string(draft['summary'])}",
        f"tags: [{tags}]",
        f"mode: {mode}",
        f"ai_assisted: {'true' if draft.get('ai') else 'false'}",
    ]
    if project:
        lines.append(f"project: {yaml_string(project)}")
    if commit:
        lines.append(f"source_repo: {yaml_string(commit.get('repo', ''))}")
        lines.append(f"source_commit: {yaml_string(commit.get('sha', ''))}")
    lines.append("---")
    lines.append("")
    lines.append(draft["body"].strip())
    lines.append("")
    return "\n".join(lines)


def infer_mode(*, requested: str, memo: str, has_commit: bool) -> str:
    if requested in ("troubleshooting", "deep-dive", "project-intro", "automation"):
        return requested
    lowered = memo.lower()
    if has_commit:
        return "troubleshooting"
    scores = {
        "project-intro": sum(
            1 for s in ("readme", "기술 스택", "## 설치", "## 실행", "폴더 구조", "아키텍처", "프로젝트 개요") if s in lowered
        ),
        "automation": sum(
            1 for s in ("github actions", "workflow", "cron", "스케줄", "자동화", "트리거", "배치", "매일") if s in lowered
        ),
        "deep-dive": sum(
            1 for s in ("질문", "q:", "a:", "답변", "물어", "chatgpt", "claude", "gemini", "ai에게", "원리", "개념") if s in lowered
        ),
        "troubleshooting": sum(
            1 for s in ("문제", "에러", "error", "traceback", "원인", "해결", "로그") if s in lowered
        ),
    }
    best = max(scores, key=lambda key: (scores[key], key == "troubleshooting"))
    return best if scores[best] > 0 else "troubleshooting"


def produce_draft(*, mode: str, memo: str, commit: dict | None, project: str, date_str: str,
                  use_ai: bool) -> tuple[dict, str]:
    prompt = build_prompt(mode=mode, memo=memo, commit=commit, project=project, date_str=date_str)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if use_ai and api_key:
        try:
            data = gemini_generate(mode=mode, prompt=prompt, model=DEFAULT_MODEL, api_key=api_key)
            draft = {
                "title": str(data.get("title", "")).strip() or "제목 없음",
                "slug": str(data.get("slug", "")),
                "summary": str(data.get("summary", "")).strip()[:160],
                "tags": data.get("tags") or [],
                "body": str(data.get("body", "")).strip() + "\n",
                "ai": True,
            }
            if len(draft["body"]) < 80:
                raise GeminiError("본문이 너무 짧습니다")
            return draft, f"gemini({DEFAULT_MODEL})"
        except (GeminiError, RuntimeError, KeyError) as exc:
            warn(f"Gemini 사용 실패, 규칙 기반 초안으로 대체합니다 — {exc}")
    elif use_ai:
        warn("GEMINI_API_KEY 가 없어 규칙 기반 초안으로 만듭니다")
    else:
        log("--no-ai: 규칙 기반 초안으로 만듭니다")
    return fallback_draft(mode=mode, memo=memo, commit=commit, project=project, date_str=date_str), "rule"


# ---------------------------------------------------------------- 실행


def publish(*, mode: str, memo: str, commit: dict | None, project: str, dt: datetime,
            use_ai: bool, dry_run: bool, force: bool, label: str = "") -> Path | None:
    date_str = dt.strftime("%Y-%m-%d")
    resolved_mode = infer_mode(requested=mode, memo=memo, has_commit=bool(commit))
    draft, engine = produce_draft(mode=resolved_mode, memo=memo, commit=commit, project=project,
                                  date_str=date_str, use_ai=use_ai)
    draft["tags"] = normalize_tags(draft.get("tags", []), resolved_mode, project)
    slug = normalize_slug(draft.get("slug", ""), mode=resolved_mode, date_str=date_str)
    markdown = compose_markdown(draft, dt=dt, mode=resolved_mode, commit=commit, project=project)

    if dry_run:
        log(f"\n===== dry-run: {slug} (mode={resolved_mode}, engine={engine}) =====")
        log(markdown)
        set_output(created="false", dry_run="true", slug=slug, engine=engine)
        return None

    POSTS_DIR.mkdir(parents=True, exist_ok=True)
    path = unique_path(slug, date_str, (commit or {}).get("sha", ""))
    path.write_text(markdown, encoding="utf-8")
    log(f"발행: {path.relative_to(ROOT)} (mode={resolved_mode}, engine={engine})")
    if label:
        log(f"  출처: {label}")
    return path


def process_inbox(*, dt: datetime, use_ai: bool, dry_run: bool, force: bool) -> list[Path]:
    if not INBOX_DIR.exists():
        log("inbox/ 가 없습니다")
        return []
    files = [p for p in sorted(INBOX_DIR.iterdir()) if p.is_file() and p.suffix.lower() in {".md", ".txt", ".markdown"}]
    files = [p for p in files if p.name.lower() not in {"readme.md", ".gitkeep"}]
    if not files:
        log("inbox/ 에 처리할 메모가 없습니다")
        return []

    written: list[Path] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        if len(text.strip()) < 20:
            warn(f"{path.name}: 내용이 너무 짧아 건너뜁니다")
            continue
        requested = "auto"
        for line in text.splitlines()[:8]:
            match = re.match(r"^\s*mode\s*[:=]\s*(troubleshooting|deep-dive|project-intro|automation|auto)",
                             line, re.IGNORECASE)
            if match:
                requested = match.group(1).lower()
        if requested == "auto":
            # 파일 이름 앞머리로 스타일을 고를 수 있습니다: qna-, project-, auto-, fix-
            prefix_map = {
                "qna": "deep-dive", "qa": "deep-dive", "deep": "deep-dive", "질문": "deep-dive",
                "project": "project-intro", "readme": "project-intro", "소개": "project-intro",
                "auto": "automation", "automation": "automation", "자동화": "automation",
                "fix": "troubleshooting", "trouble": "troubleshooting", "log": "troubleshooting",
            }
            head = re.split(r"[-_.\s]", path.name.lower())[0]
            if head in prefix_map:
                requested = prefix_map[head]
        project = ""
        for line in text.splitlines()[:8]:
            match = re.match(r"^\s*project\s*[:=]\s*(.+)$", line, re.IGNORECASE)
            if match:
                project = match.group(1).strip()
        result = publish(mode=requested, memo=text, commit=None, project=project, dt=dt,
                         use_ai=use_ai, dry_run=dry_run, force=force, label=f"inbox/{path.name}")
        if result:
            written.append(result)
            if not dry_run:
                ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
                target = ARCHIVE_DIR / path.name
                counter = 2
                while target.exists():
                    target = ARCHIVE_DIR / f"{path.stem}-{counter}{path.suffix}"
                    counter += 1
                path.rename(target)
                log(f"  원본 보관: {target.relative_to(ROOT)}")
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="커밋/메모를 블로그 글로 발행합니다.")
    parser.add_argument("--mode", default="auto", choices=MODES, help="글 스타일 (기본: auto)")
    parser.add_argument("--memo", default="", help="원문 메모 또는 대화 붙여넣기")
    parser.add_argument("--memo-file", default="", help="메모 파일 경로")
    parser.add_argument("--repo", default="", help="owner/repo")
    parser.add_argument("--sha", default="", help="커밋 SHA")
    parser.add_argument("--project", default="", help="프로젝트 이름 (표시용)")
    parser.add_argument("--inbox", action="store_true", help="inbox/ 의 메모 파일 전부 처리")
    parser.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 결과만 출력")
    parser.add_argument("--no-ai", action="store_true", help="Gemini 없이 규칙 기반 초안만")
    parser.add_argument("--force", action="store_true", help="건너뛰기 규칙 무시")
    parser.add_argument("--date", default="", help="발행 날짜 (YYYY-MM-DD, 테스트용)")
    args = parser.parse_args(argv)

    inputs = event_inputs()
    memo = args.memo or inputs.get("memo", "") or ""
    if args.memo_file:
        memo = Path(args.memo_file).read_text(encoding="utf-8")
    if not memo:
        # repository_dispatch 로 온 경우 커밋 메시지가 message 로 들어옵니다
        memo = str(inputs.get("message") or "")
    diff_stat = str(inputs.get("diff_stat") or "").strip()
    if diff_stat:
        memo = (memo + "\n\n[전달받은 변경 요약]\n" + diff_stat).strip()
    mode = args.mode if args.mode != "auto" else (inputs.get("mode") or "auto")
    repo = args.repo or inputs.get("repo") or ""
    sha = args.sha or inputs.get("sha") or ""
    project = args.project or inputs.get("project") or (repo.split("/")[-1] if repo else "")
    dry_run = args.dry_run or str(inputs.get("dry_run", "")).lower() in {"true", "1", "yes"}
    use_ai = not args.no_ai

    if args.date:
        try:
            dt = datetime.strptime(args.date, "%Y-%m-%d").replace(hour=9, tzinfo=KST)
        except ValueError:
            warn(f"--date 형식이 잘못되었습니다: {args.date}")
            return 2
    else:
        dt = today_kst()

    try:
        if args.inbox:
            written = process_inbox(dt=dt, use_ai=use_ai, dry_run=dry_run, force=args.force)
            set_output(created="true" if written else "false", count=str(len(written)),
                       posts=", ".join(str(p.relative_to(ROOT)) for p in written))
            log(f"inbox 처리 완료: {len(written)}건")
            return 0

        commit = None
        if repo and sha:
            log(f"커밋 조회: {repo}@{sha[:10]}")
            try:
                raw = fetch_commit(repo, sha)
                commit = summarize_commit(raw)
                commit["repo"] = repo
            except Exception as exc:  # 비공개 저장소·권한 부족·네트워크
                warn(f"커밋 조회 실패({exc}) — 전달받은 메시지로 진행합니다")
                commit = {
                    "repo": repo,
                    "sha": sha,
                    "message": str(inputs.get("message") or ""),
                    "author": str(inputs.get("author") or ""),
                    "files": [],
                    "files_summary": "",
                    "additions": 0,
                    "deletions": 0,
                    "patch": "",
                    "html_url": "",
                }
        elif repo or sha:
            warn("--repo 와 --sha 는 함께 있어야 합니다. 커밋 없이 진행합니다")

        reason = skip_reason(message=(commit or {}).get("message", "") or memo,
                             files=(commit or {}).get("files", []), memo=memo, sha=sha, force=args.force)
        if reason:
            log(f"건너뜀: {reason}")
            set_output(created="false", skip_reason=reason)
            return 0

        result = publish(mode=mode, memo=memo, commit=commit, project=project, dt=dt,
                         use_ai=use_ai, dry_run=dry_run, force=args.force,
                         label=f"{repo}@{(sha or '')[:7]}" if commit else "")
        set_output(created="true" if result else "false",
                   posts=str(result.relative_to(ROOT)) if result else "")
        return 0
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 — 워크플로가 조용히 성공하지 않도록
        warn(f"실패: {exc}")
        set_output(created="false", error=str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
