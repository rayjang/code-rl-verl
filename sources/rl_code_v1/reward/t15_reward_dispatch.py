#!/usr/bin/env python3
"""다중 task dispatcher — 기존 `t15_reward_multi.py` 를 **포크하지 않고 감싼다**.

  t15_repo_patch / t15_unittest_impl  → 코드 실행채점 (t15_code_reward)
  t01_*                               → T01_SCORER (수학)
  t03_* / 그 외 t15_*                  → 기존 dispatcher 그대로

기존 파일을 고치지 않는 이유: 그쪽은 학습이 돌고 있는 자산이고, 코드 트랙 추가는
라우팅 한 줄이면 되기 때문입니다. 이 모듈을 `custom_reward_function.path` 로
지정하면 됩니다.

    REWARD_PATH=rl_v1/reward/t15_reward_dispatch.py
    custom_reward_function.name=compute_score

⚠ 키 합집합이 이 파일의 존재 이유입니다.
  verl 은 배치 **첫 행의 키**로 지표 배열을 만듭니다
  (`experimental/agent_loop/agent_loop.py:1080`). 코드 행이 24키, 장문 행이 38키를
  내면 배치가 섞이는 순간 `np.mean(None)` 으로 죽습니다(2026-08-23 val 크래시와
  같은 유형). 그래서 import 시점에 **모든 채점기의 키를 모아 템플릿을 만들고**,
  각 채점기 결과를 그 위에 덮습니다. 지연 로드는 금지입니다 — 늦게 로드하면
  먼저 채점된 행과 키 집합이 달라집니다.
"""
import importlib.util as _ilu
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

CODE_SOURCES = ("t15_repo_patch", "t15_unittest_impl")
MAXRESP = int(os.environ.get("T15_MAXRESP", "15360"))
# 기존 dispatcher 위치. 없으면 코드 트랙 전용으로 동작한다(핸드오프 키트 밖에서도 돎).
T15_DIR = os.environ.get("T15_DIR", "/scratch/r919a13/data/T15_longctx")


def _load(name, path):
    spec = _ilu.spec_from_file_location(name, path)
    m = _ilu.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


import t15_code_reward as _CODE                                  # noqa: E402

_BASE = None
_base_err = ""
_p = os.path.join(T15_DIR, "t15_reward_multi.py")
if os.path.exists(_p):
    try:
        _BASE = _load("t15_reward_multi", _p)
    except Exception as e:                     # 조용히 넘기지 않는다 — 지표로 드러낸다
        _base_err = f"{type(e).__name__}: {e}"
else:
    _base_err = f"없음: {_p}"


def _tpl_from(d):
    return {k: (0.0 if isinstance(v, (int, float, bool)) else "") for k, v in d.items()}


def _code_template():
    ei = {"instance_id": "__tpl__", "valid_response_length": 1,
          "max_response_length": MAXRESP}
    return _tpl_from(_CODE.compute_score_dict("t15_unittest_impl", "", "__tpl__", ei))


def _base_template():
    if _BASE is None:
        return {}
    ei = {"gold_keys": ["__tpl__"], "question": "q", "evidence": [],
          "valid_response_length": 1, "max_response_length": MAXRESP}
    try:
        return _tpl_from(_BASE.compute_score_dict("t15_longctx_qa", "Answer: none", "__tpl__", ei))
    except Exception:
        return {}


# import 시점에 한 번만 — 지연 로드하면 행마다 키 집합이 달라진다
_TPL = {}
_TPL.update(_base_template())
_TPL.update(_code_template())
_TPL.setdefault("dispatch_base_available", 0.0)
_TPL.setdefault("dispatch_none_coerced", 0.0)


def _blank():
    out = dict(_TPL)
    out["dispatch_base_available"] = 1.0 if _BASE is not None else 0.0
    out["dispatch_none_coerced"] = 0.0
    return out


def _coerce(out):
    """계약 위반 값을 템플릿 기본값으로 되돌린다 — 배치가 죽는 것보다 낫다.

    verl 은 None/NaN 을 만나면 `np.mean(None)` 으로 죽습니다. 실제로 장문 채점기가
    `extra_info` 에 `tier`·`depth_band` 가 없는 행에서 None 을 돌려주는 것을
    확인했습니다. 여기가 verl 직전 마지막 지점이라 여기서 막되, 몇 건이었는지
    `dispatch_none_coerced` 로 남겨 조용히 덮이지 않게 합니다.
    """
    n = 0
    for k, v in list(out.items()):
        if isinstance(v, bool):
            continue
        if v is None or (isinstance(v, float) and (v != v or v in (float("inf"), float("-inf")))):
            out[k] = _TPL.get(k, 0.0)
            n += 1
        elif not isinstance(v, (int, float, str)):
            out[k] = _TPL.get(k, 0.0)
            n += 1
    out["dispatch_none_coerced"] = float(n)
    return out


def compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw):
    ds = str(data_source or "")
    out = _blank()
    if ds.startswith(CODE_SOURCES):
        d = _CODE.compute_score_dict(data_source, solution_str, ground_truth, extra_info, **kw)
    elif _BASE is not None:
        d = _BASE.compute_score_dict(data_source, solution_str, ground_truth, extra_info, **kw)
    else:
        raise RuntimeError(
            f"data_source={ds!r} 는 코드 트랙이 아닌데 기존 dispatcher 를 못 찾았습니다 "
            f"({_base_err}). T15_DIR 을 지정하세요. "
            "조용히 0점을 주면 데이터 혼입 오류가 학습 실패로 위장됩니다.")
    out.update(d)
    return _coerce(out)


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kw):
    return compute_score_dict(data_source, solution_str, ground_truth, extra_info, **kw)["score"]
