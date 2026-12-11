# inbox — 메모만 던져 두는 곳

여기에 `.md` 나 `.txt` 파일을 넣고 push 하면, GitHub Actions 가 글 형식으로 정리해서
`posts/` 에 발행하고 이 파일은 `inbox/archive/` 로 옮깁니다(원본은 지우지 않습니다).

```bash
# 예시
cp ~/Desktop/ble-ams-메모.txt inbox/
git add inbox && git commit -m "memo: ble ams" && git push
```

## 파일 이름으로 스타일 고르기

| 파일 이름 | 스타일 | 결과 |
| --- | --- | --- |
| `qna-...`, `qa-...`, `deep-...` | deep-dive | AI 대화·개념 정리 (`#딥다이브` `#Q&A`) |
| `project-...`, `readme-...` | project-intro | README·기획서를 프로젝트 소개로 (`#프로젝트`) |
| `auto-...`, `automation-...` | automation | 자동화 파이프라인 기록 (`#자동화`) |
| `fix-...`, `log-...` | troubleshooting | 에러·수정 기록 |
| 그 외 | auto | 내용을 보고 판단 |

이름 규칙 대신 파일 맨 위에 한 줄로 지정해도 됩니다.

```
mode: deep-dive        # troubleshooting | deep-dive | project-intro | automation
project: esp32-s3-pet  # 선택. 글이 어느 프로젝트 것인지 표시
```

## 어떤 내용이 잘 맞나

- AI에게 물어본 질문과 답변을 그대로 붙여넣은 텍스트 → `qna-*.txt`
- 프로젝트 `README.md` 전문 → `project-*.md`
- 워크플로 파일(`.github/workflows/*.yml`)과 그 설명 → `auto-*.txt`
- 에러 로그와 그때 고친 방법을 적어 둔 메모 → `fix-*.txt`

`문제:`, `원인:`, `해결:` 처럼 시작하는 줄을 넣어 두면 그 구조를 그대로 살립니다.

개인정보(전화번호, 주소, 실명, API 키)가 들어 있지 않은지 한 번만 확인하고 넣으세요.
원본은 `inbox/archive/` 에 남고 저장소에도 함께 커밋됩니다. 남기고 싶지 않으면 그 파일만 지우면 됩니다.
커밋에서 만든 글은 같은 커밋으로 다시 만들지 않습니다. 잘못 나왔으면 `posts/` 의 파일을 고쳐 쓰면 됩니다.
