#!/usr/bin/env python3
"""결정 (2-1) — 모델 응답에서 diff 를 꺼내는 방식.

응답 형식에 따라 실패율이 갈리는 자리다.  키트 스텁의 기본 구현은
` ```(diff|patch) ` 펜스와 raw `diff --git` 두 가지만 본다.  실제 응답은 그보다
넓게 흩어지고, 특히 **SEARCH/REPLACE 로 답하는 모델을 통째로 0점 처리**한다 —
이 데이터의 프롬프트 계보가 SEARCH/REPLACE 라 무시할 수 없다.

여기서는 6단 캐스케이드로 뽑고, 어느 경로가 걸렸는지 `fmt` 로 돌려준다.
보상 쪽에서 형식 학습 신호를 분리하려면 이 값이 필요하다(결정 2-3).

    1 fenced_diff      ```diff / ```patch 펜스
    2 fenced_any       아무 펜스인데 안에 diff 시그니처가 있는 경우
    3 raw_git          펜스 없이 `diff --git` 부터
    4 raw_unified      펜스 없이 `--- a/` + `+++ b/` 부터
    5 begin_patch      `*** Begin Patch` … `*** End Patch` (OpenAI/aider 형식) → 변환
    6 search_replace   `<solution>` SEARCH/REPLACE → 원본 파일 내용으로 unified diff 합성

여러 후보가 잡히면 **가장 늦게 나온 것**을 쓴다. 모델은 고쳐 쓰면서 뒤에 최종본을
두는 경향이 있고, 앞쪽은 설명용 예시인 경우가 많다.
"""
import difflib
import re

__all__ = ["extract_patch", "FORMATS"]

FORMATS = ("none", "fenced_diff", "fenced_any", "raw_git", "raw_unified",
           "begin_patch", "search_replace")

_FENCE = re.compile(r"```[ \t]*(\w*)[ \t]*\r?\n(.*?)```", re.S)
_DIFF_SIG = re.compile(r"^(diff --git |--- |\+\+\+ |@@ )", re.M)
_GIT_HDR = re.compile(r"^diff --git ", re.M)
_UNI_HDR = re.compile(r"^--- (?:a/|/dev/null)", re.M)
_BEGIN = re.compile(r"\*\*\* Begin Patch\r?\n(.*?)\*\*\* End Patch", re.S)
_SR = re.compile(
    r"###[ \t]*(?P<path>[^\n]+?)[ \t]*\r?\n"
    r"<<<<<<<[ \t]*SEARCH[ \t]*\r?\n(?P<search>.*?)\r?\n"
    r"=======[ \t]*\r?\n(?P<replace>.*?)\r?\n"
    r">>>>>>>[ \t]*REPLACE", re.S)


def _norm(p):
    """CRLF 정리 + 끝 개행 보장. git apply 는 끝 개행이 없으면 거부한다."""
    p = (p or "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    return (p + "\n") if p else ""


def _looks_like_diff(t):
    return bool(_DIFF_SIG.search(t or ""))


def _from_begin_patch(body):
    """`*** Update File: path` 블록을 unified diff 로 옮긴다.

    hunk 헤더의 줄번호를 모르므로 @@ 는 0으로 두고, git apply 실패 시
    `patch -p1 --fuzz=5` 폴백이 받도록 한다(swe_exec_v2 가 이미 그 순서로 시도).
    """
    out, cur = [], None
    for line in body.split("\n"):
        m = re.match(r"\*\*\* (Update|Add|Delete) File: (.+)$", line.strip())
        if m:
            cur = m.group(2).strip()
            out.append(f"diff --git a/{cur} b/{cur}")
            out.append(f"--- a/{cur}")
            out.append(f"+++ b/{cur}")
            continue
        if cur is None:
            continue
        if line.startswith("@@"):
            out.append("@@ -0,0 +0,0 @@")
        else:
            out.append(line)
    return "\n".join(out) if cur else ""


def _from_search_replace(text, buggy_files):
    """SEARCH/REPLACE 블록을 실제 파일 내용에 적용해 unified diff 를 만든다.

    파일 내용을 알아야 정확한 줄번호가 나오므로 인스턴스 레코드의 `buggy_files`
    를 받는다. 없으면 합성하지 않는다 — 줄번호를 지어내면 apply 는 되는데 엉뚱한
    위치에 붙는 최악의 경우가 생긴다.
    """
    if not buggy_files:
        return ""
    edits = {}
    for m in _SR.finditer(text):
        path = m.group("path").strip()
        edits.setdefault(path, []).append((m.group("search"), m.group("replace")))
    if not edits:
        return ""
    chunks = []
    for path, pairs in edits.items():
        src = buggy_files.get(path)
        if src is None:
            base = path.split("/")[-1]
            cand = [k for k in buggy_files if k.endswith("/" + base) or k == base]
            if len(cand) != 1:
                continue
            path, src = cand[0], buggy_files[cand[0]]
        cur = src
        for s, r in pairs:
            if cur.count(s) != 1:        # 유일 매치가 아니면 적용 위치가 모호하다
                continue
            cur = cur.replace(s, r, 1)
        if cur == src:
            continue
        d = difflib.unified_diff(src.splitlines(True), cur.splitlines(True),
                                 fromfile=f"a/{path}", tofile=f"b/{path}", n=3)
        body = "".join(d)
        if body:
            chunks.append(f"diff --git a/{path} b/{path}\n{body}")
    return "".join(chunks)


def extract_patch(solution_str, buggy_files=None):
    """(patch, fmt) 반환. 못 뽑으면 ("", "none")."""
    t = (solution_str or "").replace("\r\n", "\n")
    if not t.strip():
        return "", "none"

    fenced_diff, fenced_any = [], []
    for m in _FENCE.finditer(t):
        lang, body = (m.group(1) or "").lower(), m.group(2)
        if lang in ("diff", "patch"):
            fenced_diff.append(body)
        elif _looks_like_diff(body):
            fenced_any.append(body)
    if fenced_diff:
        return _norm(fenced_diff[-1]), "fenced_diff"
    if fenced_any:
        return _norm(fenced_any[-1]), "fenced_any"

    m = list(_GIT_HDR.finditer(t))
    if m:
        return _norm(t[m[-1].start():]), "raw_git"

    m = list(_UNI_HDR.finditer(t))
    if m:
        return _norm(t[m[-1].start():]), "raw_unified"

    m = list(_BEGIN.finditer(t))
    if m:
        conv = _from_begin_patch(m[-1].group(1))
        if conv.strip():
            return _norm(conv), "begin_patch"

    conv = _from_search_replace(t, buggy_files)
    if conv.strip():
        return _norm(conv), "search_replace"

    return "", "none"
