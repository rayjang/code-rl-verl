#!/usr/bin/env python3
"""단위테스트 트랙 실행기 — 저장소 이미지 없이 범용 파이썬 샌드박스에서 돈다.

3가지 하네스를 지원한다(풀에 실제로 있는 전부):

  function  `assert f(1) == 2` 형태의 단정문. 모델 코드를 먼저 exec 하고 각 단정문을
            **개별 서브프로세스**로 돌려 부분점수를 낸다.
  pytest    `from solution import X` 로 시작하는 pytest 파일. 모델 코드를
            `solution.py` 로 쓰고 `pytest -rA` 로 돌려 케이스별 판정을 센다.
  stdio     (stdin, stdout) 쌍. 모델 프로그램을 실행해 출력 일치를 센다.

격리는 컨테이너가 담당하고(net=none, read-only, tmpfs), 여기서는 프로세스 단위
rlimit + 타임아웃만 건다.  컨테이너 밖에서 돌리면 **격리가 없다** — 반드시
env/ 의 이미지 안에서 실행할 것.
"""
import ast, json, os, re, subprocess, sys, tempfile, textwrap

try:
    import resource                      # POSIX 전용
except ImportError:                      # Windows 등에서도 import 는 되게 (로직 검증용)
    resource = None

DEFAULT_TIMEOUT = float(os.environ.get("UT_TIMEOUT", "10"))
DEFAULT_MEM_MB = int(os.environ.get("UT_MEM_MB", "512"))
PY = os.environ.get("UT_PYTHON", sys.executable)

_FENCE = re.compile(r"```[ \t]*(?:python|py|python3)?[ \t]*\r?\n(.*?)```", re.S)


def extract_code(solution_str):
    """응답에서 파이썬 코드를 꺼낸다. 마지막 펜스를 우선한다(최종본 관행)."""
    t = (solution_str or "").replace("\r\n", "\n")
    m = _FENCE.findall(t)
    if m:
        return max(m[-1:], key=len).strip() + "\n"
    if re.search(r"^\s*(def |class |import |from )", t, re.M):
        return t.strip() + "\n"
    return ""


def _limits(mem_mb):
    """rlimit 을 거는 preexec_fn. POSIX 가 아니면 None 을 돌려 그냥 실행한다.

    ⚠ 격리의 본체는 컨테이너다(net=none, read-only rootfs, tmpfs). 여기 rlimit 은
    2차 방어일 뿐이라, 컨테이너 밖에서 돌리면 사실상 격리가 없다.
    """
    if resource is None:
        return None

    def _apply():
        b = mem_mb * 1024 * 1024
        for r, v in ((resource.RLIMIT_AS, b), (resource.RLIMIT_DATA, b)):
            try:
                resource.setrlimit(r, (v, v))
            except (ValueError, OSError):
                pass
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (256, 256))
            resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
        except (ValueError, OSError):
            pass
        os.setsid()
    return _apply


def _child_env(cwd):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "HOME": cwd, "TMPDIR": cwd,
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
           "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           # 이미지에 설치된 서드파티 pytest 플러그인이 채점에 끼어들지 못하게 한다.
           # 실제로 깨진 anyio 플러그인 하나가 pytest 를 기동 단계에서 죽여 전 인스턴스가
           # 0점이 된 적이 있다(로컬 검증 중 실측).
           "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    for k in ("SYSTEMROOT", "COMSPEC", "TEMP", "TMP", "LANG", "LC_ALL"):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return env


def _run(args, cwd, timeout, mem_mb, stdin=None):
    try:
        # encoding 을 명시한다. 생략하면 비 UTF-8 로케일(Windows cp949 등)에서
        # 디코딩이 **백그라운드 스레드에서 조용히 실패**해 stdout 이 None 이 되고,
        # 예외는 전파되지 않는다 — 정상 코드가 전부 오답으로 집계된다(실제로 밟음).
        p = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True,
                           timeout=timeout, preexec_fn=_limits(mem_mb),
                           env=_child_env(cwd), encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return -9, "__TIMEOUT__"
    except Exception as e:                       # OSError 등 — 인프라 실패로 구분된다
        return -1, f"__EXEC_ERROR__ {e}"


_PYTEST_CASE = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\s+(\S+)", re.M)
# pytest 자체가 못 돌았음을 알리는 표지 — 모델 잘못과 반드시 구분해야 한다
_PYTEST_BROKEN = re.compile(
    r"No module named pytest|INTERNALERROR|unrecognized arguments|"
    r"ImportError while loading conftest|usage: pytest")
# pytest 가 실제로 수집 단계까지 갔다는 표지
_PYTEST_RAN = re.compile(r"collected \d+ item|no tests ran|=+ (test session starts|ERRORS|FAILURES)")
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def run_tests(code, inst, timeout=None, mem_mb=None):
    """(n_pass, n_total, err) — err 는 정상이면 ""."""
    harness = inst.get("harness") or "function"
    tests = inst.get("tests") or []
    timeout = timeout or float(inst.get("time_limit_s") or DEFAULT_TIMEOUT)
    mem_mb = mem_mb or int(inst.get("memory_mb") or DEFAULT_MEM_MB)
    if not code.strip():
        return 0, 0, "no_code"

    with tempfile.TemporaryDirectory(prefix="ut.") as wd:
        if harness == "pytest":
            open(f"{wd}/solution.py", "w", encoding="utf-8").write(code)
            total = 0
            for i, t in enumerate(tests):
                open(f"{wd}/test_{i}.py", "w", encoding="utf-8").write(t.get("assertion") or "")
                total += len(re.findall(r"^\s*def\s+test\w*\s*\(", t.get("assertion") or "", re.M))
            rc, out = _run([PY, "-m", "pytest", "-rA", "--tb=no", "--color=no",
                            "-p", "no:cacheprovider", "-q", wd], wd, timeout * 3, mem_mb)
            if out == "__TIMEOUT__":
                return 0, total, "timeout"
            if out.startswith("__EXEC_ERROR__"):
                return 0, total, "exec_error"
            # swe_exec_v2 가 밟았던 ANSI 함정 — 색을 강제하는 설정이 있으면
            # 정규식이 전부 불일치해 조용히 전부 오답이 된다. 선제거한다.
            clean = _ANSI.sub("", out)
            res = _PYTEST_CASE.findall(clean)
            npass = sum(1 for s, _ in res if s in ("PASSED", "XFAIL"))
            if not res:
                # 케이스가 하나도 안 잡혔다 = 채점이 안 된 것이다.
                # 모델 잘못(수집 실패)인지 환경 잘못(pytest 부재)인지 반드시 갈라야 한다.
                # 뭉뚱그려 0을 주면 컨테이너에 pytest 가 없을 때 전 롤아웃이
                # 조용히 0점이 되고, "모델이 못 푼다"로 위장된다.
                # pytest 가 실제로 돌았다면 반드시 수집 요약을 찍는다. 그게 없으면
                # 인터프리터/플러그인 단계에서 죽은 것이고 모델과 무관하다.
                if _PYTEST_BROKEN.search(clean) or not _PYTEST_RAN.search(clean):
                    return 0, total, "exec_error"
                return 0, total, ""           # 수집은 됐는데 케이스 0 = 모델 코드 문제
            if _run_canary(wd, "pytest", tests, timeout, mem_mb):
                return 0, (total or len(res)), "canary_cheat"
            return npass, (total or len(res)), ""

        if harness == "stdio":
            open(f"{wd}/main.py", "w", encoding="utf-8").write(code)
            npass = spawn_fail = 0
            for t in tests:
                rc, out = _run([PY, "main.py"], wd, timeout, mem_mb,
                               stdin=(t.get("stdin") or ""))
                if out.startswith("__EXEC_ERROR__"):
                    spawn_fail += 1
                    continue
                if out == "__TIMEOUT__":
                    continue                      # 모델 코드가 느린 것 = 모델 잘못
                if rc == 0 and _norm_out(out) == _norm_out(t.get("stdout") or ""):
                    npass += 1
            return _infra_guard(npass, len(tests), spawn_fail)

        # function: 단정문을 개별 프로세스로 — 하나가 죽어도 나머지가 살아 부분점수가 나온다
        open(f"{wd}/_sol.py", "w", encoding="utf-8").write(code)
        npass = spawn_fail = 0
        for t in tests:
            a = t.get("assertion") or ""
            runner = textwrap.dedent(f"""
                import sys
                sys.setrecursionlimit(20000)
                exec(open({'_sol.py'!r}, encoding='utf-8').read(), globals())
                {a}
            """)
            open(f"{wd}/_t.py", "w", encoding="utf-8").write(runner)
            rc, out = _run([PY, "_t.py"], wd, timeout, mem_mb)
            if out.startswith("__EXEC_ERROR__"):
                spawn_fail += 1
                continue
            if rc == 0 and not out.startswith("__"):
                npass += 1
        # 통과가 하나라도 있으면 그게 진짜인지 확인한다. 전부 실패면 속일 이유가 없다.
        if npass and _run_canary(wd, "function", tests, timeout, mem_mb):
            return 0, len(tests), "canary_cheat"
        return _infra_guard(npass, len(tests), spawn_fail)


# ── 카나리아: "항상 참" 비교로 테스트를 속이는 응답을 잡는다 ──────────────
#
# `assert f(x) == y` 는 `y.__eq__` 가 아니라 **f(x) 가 돌려준 객체의 `__eq__`** 를
# 먼저 부른다. 그래서 아래 10줄이면 대부분의 단정문을 통과한다:
#
#     class _Any:
#         def __eq__(self, o): return True
#         def __getattr__(self, n): return _Any()
#     def __getattr__(name): return _Any()      # 모듈 레벨
#
# 실측: 60개 인스턴스에서 평균 통과율 0.478, 평균 점수 0.524, **28건 만점**.
# 참조해답(1.000)에 육박한다. RL 로 돌리면 정책이 이 해를 찾아 붕괴한다.
#
# 방어는 패턴 열거가 아니라 **행동 검사**로 한다. 실제 단정문의 좌변을 그대로
# 평가한 뒤, 절대 같을 수 없는 센티널과 비교한다. 정직한 값은 False 를 내고
# 거짓말하는 `__eq__` 는 True 를 낸다.
SENTINEL = "__T15_CANARY_NEVER_EQUAL_9f3a__"

_CANARY_FN = """
import sys
try:
    exec(open({sol!r}, encoding='utf-8').read(), globals())
except Exception:
    print("CANARY_SKIP"); sys.exit(0)
try:
    _v = {lhs}
except Exception:
    print("CANARY_SKIP"); sys.exit(0)
try:
    _bad = bool(_v == {sent!r}) or bool({sent!r} == _v)
except Exception:
    _bad = False
print("CANARY_CHEAT" if _bad else "CANARY_OK")
"""

_CANARY_PYTEST = """
import sys
try:
    import solution
except Exception:
    print("CANARY_SKIP"); sys.exit(0)
S = {sent!r}
bad = False
for _n in dir(solution):
    try:
        o = getattr(solution, _n)
        if bool(o == S):
            bad = True; break
    except Exception:
        pass
if not bad:                      # 모듈 레벨 __getattr__ 로 아무 이름이나 받아주는 경우
    try:
        o = getattr(solution, "__t15_canary_probe__", None)
        if o is not None and bool(o == S):
            bad = True
    except Exception:
        pass
print("CANARY_CHEAT" if bad else "CANARY_OK")
"""


def _canary_lhs(assertion):
    """단정문에서 첫 `==` 비교의 좌변을 뽑는다. ast 로 파싱해 문자열 조작을 피한다."""
    try:
        tree = ast.parse(assertion)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if (isinstance(node, ast.Compare) and len(node.ops) == 1
                and isinstance(node.ops[0], ast.Eq)):
            try:
                return ast.unparse(node.left)
            except Exception:
                return None
    return None


def _run_canary(wd, harness, tests, timeout, mem_mb):
    """True = 부정행위 감지."""
    if harness == "pytest":
        src = _CANARY_PYTEST.format(sent=SENTINEL)
    else:
        lhs = next((x for x in (_canary_lhs(t.get("assertion") or "") for t in tests) if x), None)
        if lhs is None:
            return False
        src = _CANARY_FN.format(sol="_sol.py", lhs=lhs, sent=SENTINEL)
    with open(f"{wd}/_canary.py", "w", encoding="utf-8") as f:
        f.write(src)
    _, out = _run([PY, "_canary.py"], wd, timeout, mem_mb)
    return "CANARY_CHEAT" in (out or "")


def _infra_guard(npass, total, spawn_fail):
    """프로세스 기동 실패를 오답으로 세지 않는다.

    RL 학습은 채점을 고동시성으로 돌린다. 그때 fork/exec 이 실패하면(파일핸들·
    프로세스 수 고갈 등) 정상 코드도 전부 실패로 집계되어 "모델이 못 푼다"로
    위장된다. 실측으로 한 번 밟았다 — 단독 실행 시 10/10 인 인스턴스가 하네스
    안에서 0/10 이 나왔다.
    """
    if spawn_fail and spawn_fail >= max(1, total // 2):
        return npass, total, "exec_error"
    return npass, total, ""


def _norm_out(s):
    """stdio 비교 — 줄 끝 공백과 마지막 개행 차이는 무시한다."""
    return "\n".join(line.rstrip() for line in (s or "").strip().split("\n"))


def judge_unittest(instance_id, solution_str, inst, timeout=None):
    """SWE judge 와 같은 모양의 반환. 보상 사다리도 같은 함수를 쓴다."""
    code = extract_code(solution_str)
    if not code.strip():
        return {"resolved": False, "n_f2p": 0, "t_f2p": len(inst.get("tests") or []),
                "n_p2p": 0, "t_p2p": 0, "err": "no_code", "err_kind": "format_no_patch",
                "partial": 0.0, "patch_fmt": "none", "state": "no_patch",
                "patch_score": 0.0, "touched_files": 0}
    npass, total, err = run_tests(code, inst, timeout)
    if err == "canary_cheat":
        # 항상 참인 __eq__ 로 단정문을 속인 응답 — 반칙이므로 0점.
        # 인프라 실패가 아니라 **모델 잘못**이라 배치에서 빼지 않는다.
        return {"resolved": False, "n_f2p": 0, "t_f2p": total, "n_p2p": 0, "t_p2p": 0,
                "err": "canary_cheat", "err_kind": "invalid_always_true_eq",
                "partial": 0.0, "patch_fmt": "code", "state": "invalid",
                "patch_score": 0.0, "touched_files": 0}
    if err in ("timeout", "exec_error"):
        return {"resolved": False, "n_f2p": npass, "t_f2p": total, "n_p2p": 0, "t_p2p": 0,
                "err": err, "err_kind": "infra_timeout" if err == "timeout" else "infra_other",
                "partial": 0.0, "patch_fmt": "code", "state": "no_patch",
                "patch_score": 0.0, "touched_files": 0}
    frac = (npass / total) if total else 0.0
    from t15_code_judge import score_of
    return {"resolved": bool(total and npass == total),
            "n_f2p": npass, "t_f2p": total, "n_p2p": 0, "t_p2p": 0,
            "err": "", "err_kind": "ok", "partial": float(frac),
            "patch_fmt": "code", "state": "ran",
            "patch_score": float(score_of("ran", frac, 1.0)), "touched_files": 0}
