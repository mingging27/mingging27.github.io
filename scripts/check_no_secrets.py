#!/usr/bin/env python3
"""공개 저장소에 올라가면 안 되는 비밀값이 섞였는지 검사합니다.

  python3 scripts/check_no_secrets.py            # 현재 폴더 전체
  python3 scripts/check_no_secrets.py out.zip    # zip 안까지

찾은 게 있으면 종료 코드 1 로 끝납니다. .github/workflows 의 빌드 단계에서 이 검사를
통과해야 배포되므로, 실수로 키를 커밋하면 사이트가 올라가지 않고 Actions 로그에 위치가 남습니다.
"""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

SKIP_DIRS = {".git", "dist", "node_modules", "__pycache__", ".venv", "venv", ".idea", ".mypy_cache"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "poetry.lock", "Pipfile.lock"}
TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".js", ".css", ".html",
    ".example", ".env", ".sh", ".gitignore", "", ".ino", ".c", ".h", ".cpp",
}

PATTERNS = [
    ("Google API 키", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("GitHub 토큰", re.compile(r"gh[pousr]_[0-9A-Za-z]{36,}")),
    ("GitHub fine-grained 토큰", re.compile(r"github_pat_[0-9A-Za-z_]{30,}")),
    ("AWS 액세스 키", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("OpenAI 키", re.compile(r"\bsk-[A-Za-z0-9]{32,}")),
    ("Slack 토큰", re.compile(r"xox[baprs]-[0-9A-Za-z\-]{10,}")),
    ("카카오 키", re.compile(r"\b[0-9a-f]{32}\b(?=.*kakao)", re.IGNORECASE)),
    ("개인 키 블록", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("JWT", re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
]

# 값이 실제로 채워진 경우만 잡습니다. 예: API_KEY=abc123...
GENERIC = re.compile(
    r"(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|password)\b"
    r"\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{20,})"
)
SAFE_VALUE_HINTS = ("os.environ", "getenv", "{{", "secrets.", "your_", "example", "<", "xxx", "redacted", "...")


def is_scannable(name: str) -> bool:
    path = Path(name)
    if path.name in SKIP_FILES:
        return False
    if any(part in SKIP_DIRS for part in path.parts):
        return False
    return path.suffix.lower() in TEXT_SUFFIXES or path.name in {".env.example", ".gitignore"}


def scan_text(text: str, label: str) -> list[str]:
    hits: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pattern in PATTERNS:
            if pattern.search(line):
                hits.append(f"{label}:{lineno}  {name}")
        match = GENERIC.search(line)
        if match and not any(hint in line for hint in SAFE_VALUE_HINTS):
            hits.append(f"{label}:{lineno}  의심스러운 값 할당 ({match.group(1)})")
    return hits


def scan_file(path: Path) -> list[str]:
    try:
        return scan_text(path.read_text(encoding="utf-8"), str(path))
    except (UnicodeDecodeError, OSError):
        return []


def scan_zip(path: Path) -> list[str]:
    hits: list[str] = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if name.endswith("/") or not is_scannable(name):
                continue
            try:
                text = archive.read(name).decode("utf-8")
            except (UnicodeDecodeError, KeyError):
                continue
            hits.extend(scan_text(text, f"{path.name}!{name}"))
    return hits


def main(argv: list[str]) -> int:
    targets = [Path(arg) for arg in argv[1:]] or [Path(".")]
    hits: list[str] = []
    scanned = 0

    for target in targets:
        if not target.exists():
            print(f"! 없음: {target}", file=sys.stderr)
            continue
        if target.is_file():
            if target.suffix.lower() == ".zip":
                hits.extend(scan_zip(target))
                scanned += 1
            elif is_scannable(str(target)):
                hits.extend(scan_file(target))
                scanned += 1
            continue
        for path in sorted(target.rglob("*")):
            if not path.is_file() or not is_scannable(str(path)):
                continue
            hits.extend(scan_file(path))
            scanned += 1

    if hits:
        print("비밀값 의심 항목:")
        for hit in hits:
            print(f"  - {hit}")
        return 1
    print(f"비밀값 검사 통과 (파일 {scanned}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
