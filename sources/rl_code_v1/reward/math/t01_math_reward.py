#!/usr/bin/env python
"""T01 수학 채점기 — `T01_SCORER` 슬롯에 꽂는 구현.

키트 스텁이 TODO 로 남긴 두 함수가 채점기의 전부입니다.

  extract_answer   응답에서 최종 답을 꺼낸다
  is_equivalent    꺼낸 답이 gold 와 같은가

스텁 기본 구현(정규식 1단 boxed + 공백제거 문자열 일치)은 `\\frac{1}{2}` 와 `0.5`,
`{1,2}` 와 `{2,1}` 을 전부 오답 처리합니다. 수학에서 이건 채점기 버그가
"모델이 못 푼다"로 위장되는 대표적 경로라(T01 문서 §7-4), 여기서는 5단계
동치 판정을 씁니다.

계약 (`t01_math_harness.py` 로 검증)
  compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict
  compute_score(...) -> float
  필수 키 score / answer_match / score_before_overlong
  전 행 같은 키 집합 · float|int|str|bool 만 · 결정적

sympy 는 **선택**입니다. 없으면 4단계까지만 돌고, 그 사실이 `math_sympy_available`
키로 드러납니다 — 조용히 성능이 떨어지지 않게.
"""
import os
import re

# sympy 와 parse_latex 는 **따로** 잡는다. `parse_latex` 는 antlr4 런타임을 추가로
# 요구하는데, 한 블록으로 묶으면 antlr 만 없어도 sympify 경로까지 통째로 꺼진다.
# 그러면 `x+1` vs `1+x` 같은 기본 동치가 조용히 오답이 된다.
try:
    import sympy
    _HAS_SYMPY = True
except Exception:
    sympy = None
    _HAS_SYMPY = False

try:
    from sympy.parsing.latex import parse_latex
    parse_latex(r"\frac{1}{2}")                    # antlr 부재는 호출 시점에 드러난다
    _HAS_LATEX = True
except Exception:
    parse_latex = None
    _HAS_LATEX = False

OVERLONG_BUFFER = int(os.environ.get("T15_OVERLONG_BUFFER", "0"))
OVERLONG_PENALTY = float(os.environ.get("T15_OVERLONG_PENALTY", "1.0"))
MAXRESP = int(os.environ.get("T15_MAXRESP", "15360"))
# sympy 는 병리적 입력에서 오래 걸린다. 길이 상한으로 막는다 — 타임아웃과 달리
# 결정성을 깨지 않는다(계약 불변식 3).
SYMPY_MAX_LEN = int(os.environ.get("T01_SYMPY_MAX_LEN", "200"))

_ANSWER_LINE = re.compile(
    r"^\s*(?:final\s+answer|answer|정답|답)\s*[:：]\s*(.+?)\s*$", re.I | re.M)
_GSM_HASH = re.compile(r"####\s*(.+?)\s*$", re.M)


# ────────────────────────────────────────────────────────────── 답 추출
def _iter_boxed(text):
    """`\\boxed{...}` 를 중괄호 균형을 세어 전부 뽑는다.

    정규식으로는 중첩을 못 센다. `\\boxed{\\frac{1}{2}}` 에서 스텁 정규식은
    `\\frac{1}{2}` 까지만 잡히는 것처럼 보이지만 중첩이 한 단계만 허용돼
    `\\boxed{\\frac{\\sqrt{2}}{2}}` 같은 2단 중첩에서 잘린 답을 돌려준다.
    """
    for m in re.finditer(r"\\boxed\s*\{", text or ""):
        i = m.end() - 1          # '{' 위치
        depth, j = 0, i
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    yield text[i + 1:j]
                    break
            j += 1


def extract_answer(text):
    """마지막 \\boxed{} → Answer:/정답: 줄 → GSM8K `####` 순."""
    t = text or ""
    boxed = list(_iter_boxed(t))
    if boxed:
        return boxed[-1].strip()
    m = _ANSWER_LINE.findall(t)
    if m:
        return m[-1].strip()
    m = _GSM_HASH.findall(t)
    if m:
        return m[-1].strip()
    return ""


# ────────────────────────────────────────────────────────── 정규화·동치
_UNIT_TAIL = re.compile(
    r"\s*(?:개|명|원|점|가지|번|cm|mm|km|kg|m|g|s|초|분|시간|일|년|dollars?|cents?|"
    r"units?|degrees?|°)\s*$", re.I)
_TEXT_CMD = re.compile(r"\\(?:text|mathrm|mbox|textbf|mathbf|operatorname)\s*\{([^{}]*)\}")


def _normalize(s):
    """표기 차이를 걷어낸다. 값을 바꾸는 변환은 하지 않는다."""
    s = str(s if s is not None else "").strip()
    s = s.replace("\\!", "").replace("\\,", "").replace("\\;", "").replace("\\ ", " ")
    s = s.replace("\\left", "").replace("\\right", "")
    s = s.replace("dfrac", "frac").replace("tfrac", "frac").replace("cfrac", "frac")
    s = _TEXT_CMD.sub(r"\1", s)
    s = s.strip("$").strip()
    s = re.sub(r"^\\\((.*)\\\)$", r"\1", s).strip()
    s = re.sub(r"^\\\[(.*)\\\]$", r"\1", s).strip()
    if s.endswith("."):
        s = s[:-1]
    s = _UNIT_TAIL.sub("", s)
    s = s.replace("\\%", "").rstrip("%").strip()
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)        # 1,234 -> 1234
    # LaTeX 로 이스케이프된 중괄호는 집합 표기다. 안 풀면 `\{1,2,3\}` 의 첫 글자가
    # '\' 라서 집합으로 인식되지 않고 순서 무관 비교가 통째로 죽는다.
    s = s.replace("\\{", "{").replace("\\}", "}")
    s = re.sub(r"\s+", "", s)
    return s


_FRAC = re.compile(r"^\\frac\{([^{}]+)\}\{([^{}]+)\}$")
_SIMPLE_FRAC = re.compile(r"^(-?\d+)\s*/\s*(-?\d+)$")


def _to_float(s):
    """숫자로 읽을 수 있으면 float, 아니면 None. 예외를 밖으로 흘리지 않는다."""
    s = _normalize(s)
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        pass
    m = _FRAC.match(s) or _SIMPLE_FRAC.match(s)
    if m:
        try:
            den = float(m.group(2))
            return float(m.group(1)) / den if den else None
        except (ValueError, ZeroDivisionError):
            return None
    m = re.match(r"^(-?\d+(?:\.\d+)?)\\?times10\^\{?(-?\d+)\}?$", s)
    if m:
        try:
            return float(m.group(1)) * (10 ** int(m.group(2)))
        except (ValueError, OverflowError):
            return None
    return None


_SEP = re.compile(r"[,;]")


def _as_collection(s):
    """`{1,2}` `(1,2)` `[1,2]` 를 (종류, 원소들)로. 아니면 None."""
    s = _normalize(s)
    if len(s) < 3 or s[0] not in "{([" or s[-1] not in "})]":
        return None
    inner = s[1:-1]
    if not inner or _SEP.search(inner) is None:
        return None
    if inner.count("{") != inner.count("}"):
        return None
    kind = "set" if s[0] == "{" else "seq"
    return kind, [p for p in _SEP.split(inner) if p != ""]


def _sympy_equal(a, b):
    """기호 동치. 실패하면 False 가 아니라 None(판정 불가)을 돌려준다."""
    if not _HAS_SYMPY or max(len(a), len(b)) > SYMPY_MAX_LEN:
        return None
    for parser in ("latex", "expr"):
        try:
            if parser == "latex":
                if not _HAS_LATEX:
                    continue
                ea, eb = parse_latex(a), parse_latex(b)
            else:
                ea = sympy.sympify(a.replace("^", "**"))
                eb = sympy.sympify(b.replace("^", "**"))
            d = sympy.simplify(ea - eb)
            if d == 0:
                return True
            if d.is_number and d.is_zero is False:
                return False
        except Exception:
            continue
    return None


def is_equivalent(pred, gold):
    """(같은가, 어느 단계에서 판정했는가). 5단계를 순서대로 시도한다."""
    if pred is None or str(pred).strip() == "":
        return False, "empty"
    np_, ng = _normalize(pred), _normalize(gold)
    if not ng:
        return False, "gold_unparsed"
    if np_ == ng:
        return True, "string"

    fa, fb = _to_float(np_), _to_float(ng)
    if fa is not None and fb is not None:
        # 상대오차 — 큰 수와 작은 수 모두에서 적당히 동작한다
        tol = 1e-6 * max(1.0, abs(fb))
        return (abs(fa - fb) <= tol), "numeric"

    ca, cb = _as_collection(np_), _as_collection(ng)
    if ca and cb:
        if ca[0] != cb[0] or len(ca[1]) != len(cb[1]):
            return False, "collection"
        if ca[0] == "set":
            ok = sorted(_normalize(x) for x in ca[1]) == sorted(_normalize(x) for x in cb[1])
        else:
            ok = all(is_equivalent(x, y)[0] for x, y in zip(ca[1], cb[1]))
        return ok, "collection"

    sy = _sympy_equal(np_, ng)
    if sy is not None:
        return sy, "sympy"
    return False, "no_match"


# ─────────────────────────────────────────────────────────────── 계약
_KEYS = ("score", "answer_match", "score_before_overlong", "overlong_penalty",
         "overlong_fraction", "overlong_active", "at_response_limit",
         "resp_tokens", "resp_limit", "math_answer_format", "math_pred_empty",
         "math_gold_unparsed", "math_sympy_available",
         "math_latex_parser_available", "math_equiv_path")


def compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw):
    ei = extra_info or {}
    pred = extract_answer(solution_str)
    ok, path = is_equivalent(pred, ground_truth)
    base = 1.0 if ok else 0.0

    rl = int(ei.get("valid_response_length") or 0)
    ml = int(ei.get("max_response_length") or MAXRESP)
    pen = frac = 0.0
    at_lim = 1.0 if (rl and ml and rl >= ml) else 0.0
    if OVERLONG_BUFFER > 0 and ml:
        exceed = rl - (ml - OVERLONG_BUFFER)
        if exceed > 0:
            frac = min(1.0, exceed / OVERLONG_BUFFER)
            pen = -frac * OVERLONG_PENALTY

    return {
        "score": float(base + pen),
        "answer_match": float(base),
        "score_before_overlong": float(base),
        "overlong_penalty": float(pen),
        "overlong_fraction": float(frac),
        "overlong_active": 1.0 if OVERLONG_BUFFER > 0 else 0.0,
        "at_response_limit": float(at_lim),
        "resp_tokens": float(rl),
        "resp_limit": float(ml),
        # 관측용 — 채점기 버그를 "모델이 못 푼다"로 위장시키지 않기 위한 키들
        "math_answer_format": 1.0 if any(_iter_boxed(solution_str or "")) else 0.0,
        "math_pred_empty": 0.0 if pred else 1.0,
        "math_gold_unparsed": 1.0 if path == "gold_unparsed" else 0.0,
        "math_sympy_available": 1.0 if _HAS_SYMPY else 0.0,
        "math_latex_parser_available": 1.0 if _HAS_LATEX else 0.0,
        "math_equiv_path": path,
    }


def compute_score(data_source, solution_str, ground_truth, extra_info=None, **kw):
    return compute_score_dict(data_source, solution_str, ground_truth, extra_info, **kw)["score"]
