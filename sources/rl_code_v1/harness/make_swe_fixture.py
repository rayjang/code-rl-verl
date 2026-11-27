"""SWE 실행경로 검증용 합성 저장소 — swe-smith 와 **같은 구조**로 만든다.

이미지 24 GiB 를 받기 전에 실행 경로(브랜치 추출 → 패치 적용 → pytest 파싱 →
F2P/P2P 판정 → 보상 사다리)를 통째로 검증하기 위한 픽스처다.

swe-smith 규칙을 그대로 따른다:
  main                  클린 상태 + 테스트 파일 있음
  <instance_id> 브랜치   버그 상태 + **테스트 파일 제거됨**
                        (그래서 run_one 이 main 에서 테스트를 복원한다)

일부러 넣은 함정 두 가지 — 실제 저장소에서 실제로 밟는 것들:
  · pyproject 의 addopts 가 색상을 강제 → pytest 요약이 ANSI 로 감싸인다
    (`swe_exec_v2` 가 2026-08-24 에 고친 조용한 오채점의 원인)
  · P2P 테스트가 F2P 와 같은 파일에 섞여 있다 → 테스트 파일 복원이 필요
"""
import json, os, shutil, subprocess, sys

OUT = os.environ.get("SWE_FIXTURE_DIR", "build/swe_fixture")
IID = "fixture__demo.0000abcd.func_basic__demo01"

BUGGY = '''\
def add(a, b):
    """두 수를 더한다."""
    return a - b          # BUG: 뺄셈


def scale(xs, k):
    """리스트의 각 원소에 k 를 곱한다."""
    return [x * k for x in xs]


def head(xs, n=1):
    """앞 n 개를 돌려준다."""
    return xs[:n]
'''

FIXED = BUGGY.replace("return a - b          # BUG: 뺄셈", "return a + b")

TESTS = '''\
from demo.core import add, scale, head


def test_add_positive():          # F2P
    assert add(2, 3) == 5


def test_add_negative():          # F2P
    assert add(-1, -1) == -2


def test_scale():                 # P2P
    assert scale([1, 2], 3) == [3, 6]


def test_head():                  # P2P
    assert head([1, 2, 3], 2) == [1, 2]
'''

# 색상을 강제해 ANSI 함정을 재현한다
PYPROJECT = '''\
[tool.pytest.ini_options]
addopts = "--color=yes"
'''


def _w(path, text):
    """항상 UTF-8 + LF 로 쓴다 (컨테이너 안과 같은 바이트가 되도록)."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def run(args, cwd, check=True):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise RuntimeError(f"{args}: {p.stderr[-400:]}")
    return p


def _gold_patch(repo):
    """버그 브랜치 -> main 방향 diff 를 git 이 만들게 한다.

    hunk 헤더의 줄 수를 손으로 쓰면 틀리고, 틀린 패치는 git apply 도 patch 도
    거부해 `patch_apply_fail` 이 된다 — gold 가 0점이 되는 그 실패다(실제로 밟음).
    """
    d = run(["git", "diff", IID, "main", "--", "demo/core.py"], repo).stdout
    return d if d.endswith("\n") else d + "\n"


def main():
    repo = os.path.abspath(os.path.join(OUT, "repo"))
    if os.path.exists(OUT):
        shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(repo, "demo"), exist_ok=True)
    os.makedirs(os.path.join(repo, "tests"), exist_ok=True)

    run(["git", "init", "-q", "-b", "main"], repo)
    run(["git", "config", "user.email", "fixture@local"], repo)
    run(["git", "config", "user.name", "fixture"], repo)
    run(["git", "config", "commit.gpgsign", "false"], repo)
    # Windows 에서 autocrlf 가 켜져 있으면 git archive 가 CRLF 로 뱉어 LF 패치가
    # 통째로 적용 실패한다(실제로 밟음). 컨테이너(리눅스)에서는 안 나는 현상이지만
    # 검증을 여기서 돌리므로 픽스처에서 꺼둔다.
    run(["git", "config", "core.autocrlf", "false"], repo)
    run(["git", "config", "core.eol", "lf"], repo)

    # ── main: 클린 + 테스트 있음
    # encoding 을 명시한다. 생략하면 Windows 에서 cp949 로 저장돼 컨테이너(UTF-8)와
    # 다른 바이트가 되고, 패치가 찾는 문자열이 안 맞는다(실제로 밟음).
    _w(f"{repo}/demo/__init__.py", "")
    _w(f"{repo}/demo/core.py", FIXED)
    _w(f"{repo}/tests/test_core.py", TESTS)
    _w(f"{repo}/pyproject.toml", PYPROJECT)
    run(["git", "add", "-A"], repo)
    run(["git", "commit", "-q", "-m", "clean"], repo)

    # ── 인스턴스 브랜치: 버그 + 테스트 제거 (swe-smith 규칙)
    run(["git", "checkout", "-q", "-b", IID], repo)
    _w(f"{repo}/demo/core.py", BUGGY)
    run(["git", "rm", "-q", "-r", "tests"], repo)
    run(["git", "add", "-A"], repo)
    run(["git", "commit", "-q", "-m", "inject bug, drop tests"], repo)
    run(["git", "checkout", "-q", "main"], repo)

    inst = {
        "instance_id": IID,
        "repo": "fixture/demo",
        "image_name": "local://fixture",
        "exec_backend": "local",
        "local_repo": repo,
        "problem_statement": "add() 가 두 수를 더하지 않고 빼고 있습니다.",
        # 수정 방향(buggy→fixed) — 이 데이터셋의 gold_patch 규약과 동일.
        # **git 이 만들게 한다.** hunk 헤더의 줄 수를 손으로 쓰면 틀리고,
        # 틀린 패치는 `patch_apply_fail` 로 떨어져 gold 가 0점이 된다(실제로 밟음).
        "gold_patch": _gold_patch(repo),
        "patch_direction": "fix",
        "FAIL_TO_PASS": ["tests/test_core.py::test_add_positive",
                         "tests/test_core.py::test_add_negative"],
        "PASS_TO_PASS": ["tests/test_core.py::test_scale",
                         "tests/test_core.py::test_head"],
    }
    idx = {"instance_id": IID, "repo": "fixture/demo", "image_name": "local://fixture",
           "sif": "local://fixture", "exec_backend": "local",
           "p_hat": 0.5, "p_hat_source": "fixture", "difficulty_0_10": 5,
           "difficulty_band": "learnable", "n_f2p": 2, "n_p2p": 2,
           "track": "t15_code_longctx", "data_source": "t15_repo_patch",
           "ability": "swe_patch_longctx"}

    os.makedirs(f"{OUT}/index", exist_ok=True)
    with open(f"{OUT}/index/t15_code_swesmith.full.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(inst, ensure_ascii=False) + "\n")
    with open(f"{OUT}/index/t15_code_swesmith.learnable.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(idx, ensure_ascii=False) + "\n")

    br = run(["git", "branch", "-a"], repo).stdout.strip().replace("\n", " ")
    print(f"픽스처 생성 -> {OUT}")
    print(f"  repo    {repo}")
    print(f"  브랜치  {br}")
    print(f"  인스턴스 {IID}")
    print(f"  F2P {len(inst['FAIL_TO_PASS'])} / P2P {len(inst['PASS_TO_PASS'])}")
    print(f"  함정    pyproject addopts=--color=yes (ANSI 오채점 재현)")


if __name__ == "__main__":
    main()
