#!/usr/bin/env python3
"""코드(SWE) 판정기 — 키트 스텁의 TODO 4곳을 채운 구현. 계약은 SWE_EXEC_PATHS.md §7.

호출측(우리)이 감싸는 것: 비동기 래핑 · per-sample 타임아웃 · 동시 실행 수 제한 ·
키 합집합 · verl 배선 · _run2 정리.  여기서는 **판정 하나**만 한다.

  ① 패치 추출      → patch_extract.py (6단 캐스케이드)
  ② 부분점수       → 아래 `score_of` 사다리
  ③ 형식실패/논리실패 구분 → err_kind + 점수 밴드 분리
  ④ P2P 회귀 감점  → 곱셈형, reg^1.5, 상한 0.60

⚠ 패치 방향 — 키트와 반대다.
  키트 full 레코드의 `patch`      : 버그 주입 방향 → gold 는 reverse=True
  이 데이터셋의 `gold_patch`      : 수정 방향     → gold 는 reverse=False
  모델 응답은 양쪽 다 수정 방향이므로 reverse=False (기본).
"""
import json, os, re, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SWE_EXEC_DIR", _HERE))
from patch_extract import extract_patch                      # noqa: E402

try:
    from swe_exec_v2 import run_one                           # noqa: E402
except Exception as _e:                                       # 실행노드 밖에서도 import 가능
    run_one = None
    _IMPORT_ERR = str(_e)

# ── 보상 사다리 상수 (REWARD_DESIGN.md 와 같이 읽을 것) ───────────────
S_NO_PATCH = 0.00        # 응답에서 diff 를 못 뽑음
S_APPLY_FAIL = 0.05      # diff 는 나왔으나 적용 실패 — 형식 신호
S_APPLIES = 0.10         # 적용은 됐고 F2P 0통과 — 논리 시작점
W_PARTIAL = 0.60         # 부분통과가 가져갈 수 있는 폭
GAMMA = 1.5              # 부분점수 곡률(>1 이면 열등가산: 절반 통과 < 절반 점수)
S_F2P_ALL = 0.85         # F2P 전부 통과했으나 P2P 회귀가 있는 경우의 상한
S_RESOLVED = 1.00        # F2P 전부 ∧ P2P 유지
# P2P 는 상위 30개만 본다. 비대칭이 핵심이다 — 못 본 회귀는 알 수 없지만,
# **관측된 회귀는 표본 오차가 아니라 확정 증거**다. 그래서 1~2건은 flaky 로 보고
# 거의 무료로 두되(감마), 대량 회귀는 확실히 깎는다(상한).
# 0.60 으로 두면 "F2P 전부 통과 + P2P 30개 전부 파괴"(0.34)가 "F2P 절반 + 무회귀"
# (0.31)보다 높아진다 — 저장소를 부순 패치가 더 나은 점수를 받는 역전이라 0.75로 올렸다.
P2P_MAX = 0.75           # P2P 회귀 최대 감점 비율(곱셈)
P2P_GAMMA = 1.5          # 회귀 곡률(>1 이면 1~2건 회귀는 거의 무료)
FLOOR_AFTER_P2P = 0.05   # 회귀 감점 후에도 형식 크레딧은 남긴다

DATA_DIR = os.environ.get("RL_INDEX_DIR", os.path.join(_HERE, "..", "data", "index"))

_IDX, _FULL = {}, {}

# 테스트 파일을 고쳐 통과시키는 보상 해킹 차단용
_TESTISH = re.compile(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$|"
                      r"(^|/)conftest\.py$|(^|/)(pytest|tox|setup)\.cfg$|(^|/)pyproject\.toml$")
_DIFF_PATH = re.compile(r"^diff --git a/(\S+) b/(\S+)", re.M)


def _load():
    """SWE 계열 인덱스를 전부 읽는다.

    파일 이름을 열거하면 나중에 추가된 인덱스를 조용히 놓친다(확장분에서 실제로
    밟았다). glob 으로 모아 읽고, 하나도 못 찾으면 예외를 낸다.
    """
    if _IDX:
        return
    import glob as _glob
    for p in sorted(_glob.glob(os.path.join(DATA_DIR, "t15_code_swesmith*.learnable.jsonl"))
                    + _glob.glob(os.path.join(DATA_DIR, "t15_code_r2e*.learnable.jsonl"))):
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            _IDX[d["instance_id"]] = d
    for p in sorted(_glob.glob(os.path.join(DATA_DIR, "t15_code_swesmith*.full.jsonl"))
                    + _glob.glob(os.path.join(DATA_DIR, "t15_code_r2e*.full.jsonl"))):
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            _FULL[d["instance_id"]] = d


def touched_paths(patch_str):
    out = []
    for m in _DIFF_PATH.finditer(patch_str or ""):
        out += [m.group(1), m.group(2)]
    for line in (patch_str or "").split("\n"):
        if line.startswith("--- a/") or line.startswith("+++ b/"):
            out.append(line[6:].strip())
    return sorted({p for p in out if p and p != "/dev/null"})


def touches_tests(patch_str, test_ids=()):
    """패치가 테스트/설정 파일을 건드리는가.

    swe_exec_v2 는 pass1 에서 테스트 파일을 main 에서 복원하지만, 모델 패치는
    그 **뒤에** 적용된다. 따라서 테스트를 수정해 통과시키는 경로가 열려 있다.
    F2P/P2P 가 가리키는 파일과 일반적인 테스트 경로를 모두 막는다.
    """
    tf = {t.split("::")[0] for t in (test_ids or [])}
    for p in touched_paths(patch_str):
        if p in tf or _TESTISH.search(p):
            return True
    return False


def score_of(state, f2p_frac, p2p_frac):
    """결정 ②③④ 를 한 곳에 모은 사다리. 순수 함수 — 하네스에서 단독 검사한다."""
    if state == "no_patch":
        return S_NO_PATCH
    if state == "apply_fail":
        return S_APPLY_FAIL
    if state == "invalid":                    # 테스트 파일 수정 등 반칙
        return 0.0
    reg = max(0.0, 1.0 - p2p_frac)
    p2p_mult = 1.0 - P2P_MAX * (reg ** P2P_GAMMA)
    if f2p_frac >= 1.0:
        if reg <= 0.0:
            return S_RESOLVED
        return max(FLOOR_AFTER_P2P, S_F2P_ALL * p2p_mult)
    base = S_APPLIES + W_PARTIAL * (max(0.0, f2p_frac) ** GAMMA)
    return max(FLOOR_AFTER_P2P, base * p2p_mult)


def _blank(err, fmt="none", state="no_patch"):
    return {"resolved": False, "n_f2p": 0, "t_f2p": 0, "n_p2p": 0, "t_p2p": 0,
            "err": err, "err_kind": _err_kind(err), "partial": 0.0,
            "patch_fmt": fmt, "state": state, "patch_score": score_of(state, 0.0, 1.0),
            "touched_files": 0}


def _err_kind(err):
    """③ 형식 실패 / 논리 실패 / 인프라 실패를 나눈다.

    셋을 같은 0으로 뭉개면 형식 학습과 논리 학습 신호가 섞인다. 인프라 실패는
    모델 탓이 아니므로 보상에서 아예 빼야 한다(호출측이 배치에서 제외).
    """
    e = (err or "").strip()
    if not e:
        return "ok"
    if e in ("empty_patch", "no_patch"):
        return "format_no_patch"
    if e == "patch_apply_fail":
        return "format_apply_fail"
    if e == "patch_touches_tests":
        return "invalid_edits_tests"
    if e in ("timeout", "extract_timeout"):
        return "infra_timeout"
    if e.startswith("sif ") or e.startswith("branch_extract_fail") or e == "unknown_instance":
        return "infra_env"
    if e == "canary_cheat":
        return "invalid_always_true_eq"
    if e == "no_valid_f2p":
        return "infra_data"
    return "infra_other"


def judge(instance_id, patch_str, timeout=900, buggy_files=None, raw_response=None):
    """실행채점 1건. 동기 함수 — 호출측이 스레드풀로 감싼다.

    patch_str 에 원문 응답을 그대로 넘겨도 된다(추출은 여기서 한다).
    """
    _load()
    w, inst = _IDX.get(instance_id), _FULL.get(instance_id)
    if w is None or inst is None:
        return _blank("unknown_instance")

    if buggy_files is None:
        bf = inst.get("buggy_files")
        if isinstance(bf, str):
            try:
                bf = json.loads(bf)
            except Exception:
                bf = None
        buggy_files = bf

    text = raw_response if raw_response is not None else patch_str
    patch, fmt = extract_patch(text, buggy_files)
    if not patch.strip():
        return _blank("empty_patch", fmt)

    f2p_ids = inst.get("FAIL_TO_PASS") or []
    p2p_ids = (inst.get("PASS_TO_PASS") or [])[:30]
    if touches_tests(patch, list(f2p_ids) + list(p2p_ids)):
        d = _blank("patch_touches_tests", fmt, "invalid")
        d["touched_files"] = len(touched_paths(patch))
        return d

    backend = inst.get("exec_backend", "swe_smith")
    if backend == "local" or os.environ.get("SWE_BACKEND") == "local":
        # 검증 전용 — 격리 없음. 컨테이너 없이 실행경로를 확인할 때만 쓴다.
        from swe_exec_local import run_one_local
        r = run_one_local(inst, patch, timeout=min(timeout, 300), reverse=False)
    else:
        if run_one is None:
            return _blank(f"sif exec 불가: {_IMPORT_ERR}", fmt)
        r = run_one("smith" if backend == "swe_smith" else "gym",
                    inst, patch, timeout=timeout, sif=w["sif"], reverse=False)

    err = r.get("err") or ""
    if err and err != "patch_apply_fail":
        d = _blank(err, fmt, "no_patch")
        d["patch_score"] = 0.0
        return d
    if err == "patch_apply_fail":
        d = _blank("patch_apply_fail", fmt, "apply_fail")
        d["touched_files"] = len(touched_paths(patch))
        return d

    t_f2p, t_p2p = r.get("t_f2p") or 0, r.get("t_p2p") or 0
    f2p_frac = (r.get("n_f2p", 0) / t_f2p) if t_f2p else 0.0
    p2p_frac = (r.get("n_p2p", 0) / t_p2p) if t_p2p else 1.0
    return {"resolved": bool(r.get("resolved")),
            "n_f2p": int(r.get("n_f2p", 0)), "t_f2p": int(t_f2p),
            "n_p2p": int(r.get("n_p2p", 0)), "t_p2p": int(t_p2p),
            "err": "", "err_kind": "ok",
            "partial": float(f2p_frac),
            "patch_fmt": fmt, "state": "ran",
            "patch_score": float(score_of("ran", f2p_frac, p2p_frac)),
            "touched_files": len(touched_paths(patch))}
