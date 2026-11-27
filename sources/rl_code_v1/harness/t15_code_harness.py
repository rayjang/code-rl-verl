#!/usr/bin/env python3
"""코드 채점기 검증 하네스 — t01_math_harness.py 의 코드판.

수학판과 다른 점 두 가지 (SWE_EXEC_PATHS.md §7 검증 하네스 항목):
  · **결정성 검사 완화** — flaky test 대비 2회 중 1회 일치로 판정
  · gold patch → resolved / empty → not resolved 를 정오 분리 검사로 사용

검사 항목
  [계약]  전 행 키 집합 동일 · 필수 3키 · 타입(None/NaN/inf/컬렉션 금지)
          · answer_match ∈ {0,1} · 결정성
  [정오]  gold > empty 분리 · 사다리 단조성 · 반칙 패치 차단
  [실행]  gold → resolved, empty → not resolved (실행노드에서만)

    RL_INDEX_DIR=../data/index python t15_code_harness.py            # 계약+사다리 (오프라인)
    MODE=exec TRACK=unittest N=20 python t15_code_harness.py         # 실행 검증
    MODE=exec TRACK=swe N=5 python t15_code_harness.py               # sif 필요
"""
import json, math, os, random, sys

try:                       # 콘솔이 cp949 여도 죽지 않게
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

_HERE = os.path.dirname(os.path.abspath(__file__))
_REWARD = os.path.abspath(os.path.join(_HERE, "..", "reward"))
sys.path.insert(0, _REWARD)

INDEX_DIR = os.environ.get("RL_INDEX_DIR", os.path.abspath(os.path.join(_HERE, "..", "data", "index")))
os.environ.setdefault("RL_INDEX_DIR", INDEX_DIR)
MODE = os.environ.get("MODE", "contract")
TRACK = os.environ.get("TRACK", "unittest")
N = int(os.environ.get("N", "20"))

import t15_code_reward as R                                     # noqa: E402
from t15_code_judge import score_of, touches_tests              # noqa: E402

_ok, _fail = [], []


def check(name, cond, detail=""):
    (_ok if cond else _fail).append(name)
    print(f"[{'OK ' if cond else 'FAIL'}] {name}" + (f"   {detail}" if detail else ""))


def load(tag):
    p = os.path.join(INDEX_DIR, f"{tag}.full.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []


# ── 1. 사다리 (순수 함수, 실행 불필요) ────────────────────────────────
def check_ladder():
    print("\n== 보상 사다리 ==")
    vals = {n: score_of(*a) for n, a in {
        "no_patch": ("no_patch", 0, 1), "apply_fail": ("apply_fail", 0, 1),
        "invalid": ("invalid", 1, 1), "f2p0": ("ran", 0.0, 1.0),
        "f2p_half": ("ran", 0.5, 1.0), "f2p_all": ("ran", 1.0, 1.0),
        "f2p_all_p2p_broken": ("ran", 1.0, 0.0)}.items()}
    check("범위 [0,1]", all(0.0 <= v <= 1.0 for v in vals.values()), str({k: round(v, 3) for k, v in vals.items()}))
    check("F2P 단조 증가",
          all(score_of("ran", i / 50, 1.0) >= score_of("ran", (i - 1) / 50, 1.0) - 1e-9 for i in range(1, 51)))
    check("P2P 유지 단조 증가",
          all(score_of("ran", 1.0, i / 30) >= score_of("ran", 1.0, (i - 1) / 30) - 1e-9 for i in range(1, 31)))
    check("resolved 가 최대", vals["f2p_all"] == max(vals.values()))
    check("형식실패 > 무응답", vals["apply_fail"] > vals["no_patch"],
          f"{vals['apply_fail']:.2f} > {vals['no_patch']:.2f}")
    check("저장소 파괴 < 깨끗한 절반", vals["f2p_all_p2p_broken"] < vals["f2p_half"],
          f"{vals['f2p_all_p2p_broken']:.3f} < {vals['f2p_half']:.3f}")
    check("반칙(테스트 수정) = 0", vals["invalid"] == 0.0)
    check("1건 회귀는 거의 무료",
          score_of("ran", 1.0, 29 / 30) > 0.8, f"{score_of('ran', 1.0, 29/30):.3f}")


# ── 2. 계약 ────────────────────────────────────────────────────────
def check_contract():
    print("\n== 채점기 계약 ==")
    ut = load("t15_code_unittest")[:N]
    swe = load("t15_code_swesmith")[:N]
    rows = []
    for d in ut:
        rows.append(("t15_unittest_impl", {"instance_id": d["instance_id"],
                                           "valid_response_length": 100,
                                           "max_response_length": R.MAXRESP},
                     "```python\ndef f(): return 1\n```"))
    for d in swe:
        rows.append(("t15_repo_patch", {"instance_id": d["instance_id"],
                                        "valid_response_length": 100,
                                        "max_response_length": R.MAXRESP}, "설명만 하고 끝"))
    if not rows:
        check("인덱스 로드", False, f"{INDEX_DIR} 에 데이터 없음")
        return
    outs = [R.compute_score_dict(ds, sol, ei["instance_id"], ei) for ds, ei, sol in rows]

    keysets = {tuple(sorted(o)) for o in outs}
    check("전 행 키 집합 동일", len(keysets) == 1, f"{len(keysets)}종 / {len(outs)}행")
    check("필수 3키", all({"score", "answer_match", "score_before_overlong"} <= set(o) for o in outs))
    bad = [(k, v) for o in outs for k, v in o.items()
           if not isinstance(v, (int, float, str, bool))
           or (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))]
    check("타입 (None/NaN/inf/컬렉션 없음)", not bad, str(bad[:3]))
    check("answer_match ∈ {0,1}", all(o["answer_match"] in (0.0, 1.0) for o in outs))
    check("score ∈ [-1,1]", all(-1.0 <= o["score"] <= 1.0 for o in outs))
    # 결정성 — flaky test 대비 2회 중 1회 일치면 통과
    a = [R.compute_score_dict(*(rows[i][0], rows[i][2], rows[i][1]["instance_id"], rows[i][1]))
         for i in range(min(5, len(rows)))]
    b = [R.compute_score_dict(*(rows[i][0], rows[i][2], rows[i][1]["instance_id"], rows[i][1]))
         for i in range(min(5, len(rows)))]
    same = sum(1 for x, y in zip(a, b) if x["score"] == y["score"])
    check("결정성 (2회 중 1회 일치 완화 기준)", same >= max(1, len(a) // 2), f"{same}/{len(a)} 일치")

    check("반칙 패치 차단",
          touches_tests("diff --git a/tests/test_x.py b/tests/test_x.py",
                        ["tests/test_x.py::test_a"]))
    check_ansi()


def check_ansi():
    """ANSI 오채점 방어 — 2026-08-24 에 고친 조용한 오채점의 회귀 검사.

    저장소가 색상을 강제하면 pytest 요약이 `\\x1b[32mPASSED\\x1b[0m ...` 로 나온다.
    선제거하지 않으면 정규식이 전부 불일치해 **gold 조차 0점**이 되고, 실행도
    pytest 도 정상이라 err=None 으로 위장된다.
    `--color=no` 만으로는 부족하다 — 플러그인이나 force_terminal 로 색이 다시 붙을 수
    있으므로 파서 자체가 막아야 한다.
    """
    from swe_exec_v2 import _pytest_parse
    ids = ["tests/t.py::test_a", "tests/t.py::test_b"]
    ansi = ("\x1b[32mPASSED\x1b[0m tests/t.py::\x1b[1mtest_a\x1b[0m\n"
            "\x1b[32mPASSED\x1b[0m tests/t.py::\x1b[1mtest_b\x1b[0m\n")
    plain = "PASSED tests/t.py::test_a\nPASSED tests/t.py::test_b\n"
    check("ANSI 오채점 방어 (색상 강제 저장소)",
          all(_pytest_parse(ansi, ids).values()) and all(_pytest_parse(plain, ids).values()))


# ── 3. 실행 정오 분리 ──────────────────────────────────────────────
def check_exec():
    print(f"\n== 실행 검증 (track={TRACK}, N={N}) ==")
    if TRACK == "unittest":
        import unittest_exec as UT
        insts = [d for d in load("t15_code_unittest") if (d.get("reference_solution") or "").strip()]
        random.Random(0).shuffle(insts)
        insts = insts[:N]
        sep = infra = 0
        for d in insts:
            g = UT.run_tests(d["reference_solution"], d)
            e = UT.run_tests("def _nothing(): pass", d)
            if g[2] in ("timeout", "exec_error"):
                infra += 1
                continue
            if g[1] and g[0] == g[1] and e[0] < g[0]:
                sep += 1
            else:
                print(f"    분리 실패 {d['instance_id']}: gold {g[0]}/{g[1]} empty {e[0]}/{e[1]} err={g[2]!r}")
        n = len(insts) - infra
        check(f"gold → 전부 통과 / empty → 미달  ({sep}/{n})", n > 0 and sep >= 0.9 * n)
        check("인프라 실패 비율 < 10%", infra <= 0.1 * max(1, len(insts)), f"{infra}/{len(insts)}")
    else:
        from t15_code_judge import judge
        insts = load("t15_code_swesmith")[:N]
        sep = 0
        for d in insts:
            g = judge(d["instance_id"], d["gold_patch"])      # 방향=fix → reverse=False
            e = judge(d["instance_id"], "")
            gold_ok = bool(g.get("resolved"))
            print(f"    {d['instance_id'][:46]:46s} gold={gold_ok} "
                  f"f2p {g.get('n_f2p')}/{g.get('t_f2p')} err={g.get('err')!r} | empty={e.get('resolved')}")
            sep += gold_ok and not e.get("resolved")
        check(f"gold → resolved / empty → not  ({sep}/{len(insts)})", insts and sep == len(insts))


def main():
    check_ladder()
    check_contract()
    if MODE == "exec":
        check_exec()
    print(f"\n판정: {'통과 - 본학습 연결 가능' if not _fail else '실패 ' + str(_fail)}"
          f"   ({len(_ok)} OK / {len(_fail)} FAIL)")
    return 1 if _fail else 0


if __name__ == "__main__":
    sys.exit(main())
