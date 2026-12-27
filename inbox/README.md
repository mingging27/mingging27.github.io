# inbox

`.md` 또는 `.txt` 파일을 추가하고 push하면 GitHub Actions가 글 형식으로 정리하여 `posts/`에 발행하고, 원본은 `inbox/archive/`로 이동한다.

```bash
# 예시
cp ~/Desktop/ble-ams-메모.txt inbox/
git add inbox && git commit -m "memo: ble ams" && git push
```

## 파일 이름별 스타일

| 파일 이름 | 스타일 | 결과 |
| --- | --- | --- |
| `qna-...`, `qa-...`, `deep-...` | deep-dive | AI 대화·개념 정리 (`#딥다이브` `#Q&A`) |
| `project-...`, `readme-...` | project-intro | README·기획서 기반 프로젝트 소개 (`#프로젝트`) |
| `auto-...`, `automation-...` | automation | 자동화 파이프라인 기록 (`#자동화`) |
| `fix-...`, `log-...` | troubleshooting | 에러·수정 기록 |
| 그 외 | auto | 내용에 따라 자동 결정 |

파일 상단에 스타일을 직접 지정할 수도 있다.

```
mode: deep-dive        # troubleshooting | deep-dive | project-intro | automation
project: esp32-s3-pet  # 선택 사항, 글에 표시할 프로젝트 이름
```

## 적합한 자료

- AI 대화의 질문과 답변 → `qna-*.txt`
- 프로젝트 `README.md` 전문 → `project-*.md`
- 워크플로 파일(`.github/workflows/*.yml`) 및 설명 → `auto-*.txt`
- 에러 로그 및 해결 과정 메모 → `fix-*.txt`

`문제:`, `원인:`, `해결:`로 시작하는 줄을 포함하면 해당 구조가 유지된다.

## 주의 사항

- 글은 공개되므로 개인정보(전화번호, 주소, 실명, API 키)가 포함되지 않았는지 확인한 후 추가한다.
- 원본은 `inbox/archive/`에 저장되어 함께 커밋되므로, 보관하지 않으려면 해당 파일을 삭제한다.
- 동일 커밋으로는 글을 다시 생성하지 않으므로, 수정이 필요하면 `posts/`의 파일을 직접 수정한다.
