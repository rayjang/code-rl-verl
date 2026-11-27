#!/usr/bin/env python3
"""코드 RL 보상 — `compute_score_dict` 계약 구현 (T01_MATH_SCORER_LOCATIONS.md §1).

라우팅
  data_source `t15_repo_patch`   → SWE 실행채점 (t15_code_judge.judge)
  data_source `t15_unittest_impl`→ 단위테스트 실행 (unittest_exec.judge_unittest)

계약 3불변식
  1. **모든 행이 같은 키 집합**을 반환한다. 조건부로 키를 넣고 빼면 verl 이 배치 첫 행의
     키로 지표 배열을 만들다 죽는다. → `_KEYS` 를 항상 전부 채운다.
  2. 값은 float/int/str/bool 만. None·NaN·inf·list·dict 금지. → `_clean()` 이 강제한다.
  3. 결정적. 난수·시각 의존 금지.

DDCA 가 쓰는 3키
  score                  최종 보상(overlong 감점 반영 후)
  answer_match           0/1 정오 — **부분점수가 아니라 resolved 여부**여야 한다.
                         감점·부분점수가 섞인 값을 쓰면 정답 클러스터가 오염된다.
  score_before_overlong  감점 전 점수
"""
import json, math, os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import t15_code_judge as CJ                                    # noqa: E402
import unittest_exec as UT                                     # noqa: E402

INDEX_DIR = os.environ.get("RL_INDEX_DIR", os.path.join(_HERE, "..", "data", "index"))
MAXRESP = int(os.environ.get("T15_MAXRESP", "15360"))
OVERLONG_BUFFER = int(os.environ.get("T15_OVERLONG_BUFFER", "0"))
OVERLONG_PENALTY = float(os.environ.get("T15_OVERLONG_PENALTY", "1.0"))
JUDGE_TIMEOUT = int(os.environ.get("T15_CODE_TIMEOUT", "900"))
# 인프라 실패(sif 부재·타임아웃)를 0점으로 주면 "모델이 못 푼다"로 위장된다.
# 기본은 0.0 이되 `infra_excluded=1` 로 표시해 호출측이 배치에서 뺄 수 있게 한다.
INFRA_SCORE = float(os.environ.get("T15_CODE_INFRA_SCORE", "0.0"))

_UT_FULL = {}

_KEYS = {
    "score": 0.0, "answer_match": 0.0, "score_before_overlong": 0.0,
    "code_resolved": 0.0, "code_partial": 0.0,
    "code_n_f2p": 0.0, "code_t_f2p": 0.0, "code_n_p2p": 0.0, "code_t_p2p": 0.0,
    "code_p2p_regressed": 0.0, "code_touched_files": 0.0,
    "fmt_extracted": 0.0, "fmt_applied": 0.0, "fmt_invalid_edit": 0.0,
    "infra_excluded": 0.0,
    "err_kind": "", "patch_fmt": "", "track": "",
    "overlong_penalty": 0.0, "overlong_fraction": 0.0, "overlong_active": 0.0,
    "at_response_limit": 0.0, "resp_tokens": 0.0, "resp_limit": 0.0,
}


def _load_ut():
    """단위테스트 인덱스를 전부 읽는다.

    파일 이름을 고정하면 확장분(`*_ext.full.jsonl`)을 놓쳐 그 인스턴스가 전부
    `unknown_instance` 가 된다 — 인프라 실패로 분류돼 보상에서 빠지므로,
    데이터가 늘었는데 학습에는 안 들어오는 것을 눈치채기 어렵다.
    """
    if _UT_FULL:
        return
    import glob as _glob
    for p in sorted(_glob.glob(os.path.join(INDEX_DIR, "t15_code_unittest*.full.jsonl"))):
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            _UT_FULL[d["instance_id"]] = d
    if not _UT_FULL:
        raise RuntimeError(
            f"단위테스트 인덱스를 못 찾았습니다: {INDEX_DIR}/t15_code_unittest*.full.jsonl — "
            "RL_INDEX_DIR 을 확인하세요. 조용히 0점을 주면 데이터 배선 오류가 "
            "학습 실패로 위장됩니다.")


def _clean(v):
    """계약 불변식 2 — 값 타입을 강제한다."""
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        f = float(v)
        return 0.0 if (math.isnan(f) or math.isinf(f)) else f
    if isinstance(v, str):
        return v
    return 0.0


def _overlong(score, ei):
    """t15_reward_v3 와 같은 shaping 산식."""
    ei = ei or {}
    rl = ei.get("valid_response_length")
    ml = int(ei.get("max_response_length") or MAXRESP)
    rl_i = int(rl) if rl is not None else 0
    pen = frac = 0.0
    at_lim = 1.0 if (rl is not None and ml and rl_i >= ml) else 0.0
    if rl is not None and ml and OVERLONG_BUFFER > 0:
        exceed = rl_i - (ml - OVERLONG_BUFFER)
        if exceed > 0:
            frac = min(1.0, exceed / OVERLONG_BUFFER)
            pen = -frac * OVERLONG_PENALTY
    return {"overlong_penalty": pen, "overlong_fraction": frac,
            "overlong_active": 1.0 if OVERLONG_BUFFER > 0 else 0.0,
            "at_response_limit": at_lim, "resp_tokens": float(rl_i),
            "resp_limit": float(ml)}


def compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw):
    ei = extra_info or {}
    ds = str(data_source or "")
    iid = str(ei.get("instance_id") or ground_truth or "")
    out = dict(_KEYS)

    if ds.startswith("t15_unittest"):
        out["track"] = "unittest"
        _load_ut()
        inst = _UT_FULL.get(iid)
        if inst is None:
            r = {"err": "unknown_instance", "err_kind": "infra_env", "patch_score": 0.0,
                 "resolved": False, "partial": 0.0, "n_f2p": 0, "t_f2p": 0,
                 "n_p2p": 0, "t_p2p": 0, "patch_fmt": "none", "touched_files": 0}
        else:
            r = UT.judge_unittest(iid, solution_str, inst,
                                  timeout=float(inst.get("time_limit_s") or 10))
    else:
        out["track"] = "swe_patch"
        r = CJ.judge(iid, solution_str, timeout=JUDGE_TIMEOUT, raw_response=solution_str)

    kind = r.get("err_kind") or "ok"
    infra = kind.startswith("infra_")
    base = INFRA_SCORE if infra else float(r.get("patch_score") or 0.0)

    t_p2p = float(r.get("t_p2p") or 0)
    n_p2p = float(r.get("n_p2p") or 0)
    out.update({
        "code_resolved": 1.0 if r.get("resolved") else 0.0,
        "code_partial": float(r.get("partial") or 0.0),
        "code_n_f2p": float(r.get("n_f2p") or 0), "code_t_f2p": float(r.get("t_f2p") or 0),
        "code_n_p2p": n_p2p, "code_t_p2p": t_p2p,
        "code_p2p_regressed": max(0.0, t_p2p - n_p2p),
        "code_touched_files": float(r.get("touched_files") or 0),
        # ③ 형식 축과 논리 축을 따로 관측할 수 있게 분리해 둔다
        "fmt_extracted": 0.0 if kind == "format_no_patch" else 1.0,
        "fmt_applied": 1.0 if r.get("state") in ("ran",) else 0.0,
        "fmt_invalid_edit": 1.0 if kind == "invalid_edits_tests" else 0.0,
        "infra_excluded": 1.0 if infra else 0.0,
        "err_kind": kind, "patch_fmt": str(r.get("patch_fmt") or ""),
    })

    ov = _overlong(base, ei)
    out.update(ov)
    out["score_before_overlong"] = base
    out["score"] = base + ov["overlong_penalty"]
    # DDCA 정답 클러스터는 resolved 로만 가른다 — 부분점수를 섞으면 길이 신호가 오염된다
    out["answer_match"] = 1.0 if r.get("resolved") else 0.0
    return {k: _clean(v) for k, v in out.items()}


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kw):
    return compute_score_dict(data_source, solution_str, ground_truth, extra_info, **kw)["score"]
