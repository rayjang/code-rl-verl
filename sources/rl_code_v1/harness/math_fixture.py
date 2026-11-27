"""수학 채점기 검증용 픽스처 — 소박한 채점기가 틀리는 경우를 모았다.

키트 하네스(`t01_math_harness.py`)는 응답을 `\\boxed{gold}` 로 만들어 넣으므로
**표기가 완전히 같은 경우만** 검사한다. 실제 롤아웃은 `1/2` 를 `\\frac{1}{2}` 로,
`0.5` 를 `\\frac12` 로 쓴다. 그 차이를 오답 처리하면 채점기 버그가
"모델이 못 푼다"로 위장된다(T01 문서 §7-4).

여기서는 (gold, 모델응답, 정답여부) 3열로 만들어 **동치 판정 자체**를 검사한다.
"""
import json, os

# (gold, 응답 본문, 같아야 하는가, 설명)
CASES = [
    # ── 같아야 하는 것 ──────────────────────────────────────────────
    ("42", r"\boxed{42}", True, "완전 일치"),
    ("42", r"\boxed{42.0}", True, "정수 vs 소수"),
    ("42", r"\boxed{ 42 }", True, "공백"),
    ("42", r"\boxed{42개}", True, "단위 꼬리"),
    ("1234", r"\boxed{1,234}", True, "천단위 쉼표"),
    (r"\frac{1}{2}", r"\boxed{\frac{1}{2}}", True, "분수 일치"),
    (r"\frac{1}{2}", r"\boxed{\dfrac{1}{2}}", True, "dfrac"),
    (r"\frac{1}{2}", r"\boxed{0.5}", True, "분수 vs 소수"),
    (r"\frac{1}{2}", r"\boxed{1/2}", True, "슬래시 분수"),
    ("0.5", r"\boxed{\frac{1}{2}}", True, "역방향"),
    (r"\frac{\sqrt{2}}{2}", r"\boxed{\frac{\sqrt{2}}{2}}", True, "2단 중첩 boxed"),
    ("-3", r"\boxed{-3}", True, "음수"),
    ("50", r"\boxed{50\%}", True, "퍼센트 기호"),
    ("x+1", r"\boxed{1+x}", True, "교환법칙(sympy 경로)"),
    (r"\{1,2,3\}", r"\boxed{\{3,2,1\}}", True, "집합 순서 무관"),
    ("(1,2)", r"\boxed{(1, 2)}", True, "순서쌍 공백"),
    ("42", "풀이 생략.\nAnswer: 42", True, "Answer: 줄"),
    ("42", "계산 결과입니다.\n정답: 42", True, "정답: 줄"),
    ("42", "설명\n#### 42", True, "GSM8K ####"),
    ("42", r"먼저 \boxed{7} 을 구하고, 최종적으로 \boxed{42}", True, "마지막 boxed 채택"),
    (r"\text{42}", r"\boxed{42}", True, "text 명령"),
    ("2", r"\boxed{$2$}", True, "달러 기호"),
    # ── 달라야 하는 것 ──────────────────────────────────────────────
    ("42", r"\boxed{43}", False, "다른 값"),
    ("42", r"\boxed{4.2}", False, "자릿수 다름"),
    ("42", "풀이만 있고 답이 없음", False, "답 없음"),
    ("42", "", False, "빈 응답"),
    (r"\frac{1}{2}", r"\boxed{\frac{1}{3}}", False, "다른 분수"),
    (r"\{1,2,3\}", r"\boxed{\{1,2\}}", False, "원소 수 다름"),
    ("(1,2)", r"\boxed{(2,1)}", False, "순서쌍은 순서 중요"),
    ("x+1", r"\boxed{x+2}", False, "다른 식"),
    ("-3", r"\boxed{3}", False, "부호"),
]


def main():
    out = "build/math_fixture.jsonl"
    os.makedirs("build", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for i, (gold, resp, want, note) in enumerate(CASES):
            f.write(json.dumps({"uid": f"fix-{i:03d}", "question_ko": f"픽스처 {note}",
                                "answer": gold, "_resp": resp, "_want": want,
                                "_note": note}, ensure_ascii=False) + "\n")
    resp = "build/math_fixture_resp.jsonl"
    with open(resp, "w", encoding="utf-8", newline="\n") as f:
        for i, (_, r, _, _) in enumerate(CASES):
            f.write(json.dumps({"uid": f"fix-{i:03d}", "response": r}, ensure_ascii=False) + "\n")
    print(f"{len(CASES)}건 -> {out} / {resp}")
    print(f"  같아야 하는 것 {sum(1 for c in CASES if c[2])} / 달라야 하는 것 {sum(1 for c in CASES if not c[2])}")


if __name__ == "__main__":
    main()
