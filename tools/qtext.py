#!/usr/bin/env python3
"""간단한 텍스트 형식으로 쓴 연습 문제를 사이트용 JSON 배열로 바꾼다.

사용법:  python3 tools/qtext.py <섹션 id> <입력.txt> <출력.json>

입력 형식 (문제마다 반복):

    @ dm-101
    문제 본문. 여러 줄이어도 된다.
    ```apex            (선택: 코드 조각. 언어 표시는 생략 가능)
    코드
    ```
    - 오답 보기 | 이 보기가 틀린 이유
    + 정답 보기 | 이 보기가 맞는 이유
    > 전체 해설 (여러 줄이면 > 로 시작하는 줄을 이어서 쓴다)

- 보기는 `-`(오답) 또는 `+`(정답)로 시작하고, ` | ` 뒤에 그 보기에 대한 해설을 쓴다.
- `+`가 2개 이상이면 복수 정답 문제("N개를 고르세요")가 된다.
- 빈 줄과 `#`으로 시작하는 줄은 무시한다.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def parse(text: str, section: str) -> list[dict]:
    questions: list[dict] = []
    cur: dict | None = None
    in_code = False
    code: list[str] = []

    def finish() -> None:
        if cur is None:
            return
        if not cur["options"] or not cur["answer"] or not cur["explain"]:
            raise ValueError(f"{cur['id']}: 보기, 정답, 해설 중 빠진 것이 있음")
        cur["q"] = "\n".join(cur["q"]).strip()
        cur["explain"] = " ".join(cur["explain"]).strip()
        questions.append(cur)

    for raw in text.splitlines():
        line = raw.rstrip()
        if in_code:
            if line.strip() == "```":
                cur["code"] = "\n".join(code)
                in_code = False
            else:
                code.append(raw)
            continue
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@ "):
            finish()
            cur = {"id": line[2:].strip(), "section": section, "q": [], "options": [], "answer": [], "explain": [], "notes": []}
            continue
        if cur is None:
            raise ValueError(f"문제 id(@ ...) 없이 시작한 줄: {line}")
        if line.startswith("```"):
            in_code, code = True, []
            lang = line[3:].strip()
            if lang:
                cur["lang"] = lang
        elif line.startswith(("- ", "+ ")):
            body, sep, note = line[2:].partition(" | ")
            if not sep:
                raise ValueError(f"{cur['id']}: 보기에 ' | 해설' 이 없음: {line}")
            if line[0] == "+":
                cur["answer"].append(len(cur["options"]))
            cur["options"].append(body.strip())
            cur["notes"].append(note.strip())
        elif line.startswith(">"):
            cur["explain"].append(line[1:].strip())
        elif cur["options"]:
            raise ValueError(f"{cur['id']}: 보기 뒤에 알 수 없는 줄: {line}")
        else:
            cur["q"].append(line)
    finish()
    return questions


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    section, src, dst = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    qs = parse(src.read_text(encoding="utf-8"), section)
    dst.write_text(json.dumps(qs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    multi = sum(len(q["answer"]) > 1 for q in qs)
    print(f"{dst}: 문제 {len(qs)}개 (복수 정답 {multi}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
