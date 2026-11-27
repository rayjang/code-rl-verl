#!/usr/bin/env python3
"""SWE 실행경로 **검증용** 로컬 백엔드 — 컨테이너 없이 같은 순서를 재현한다.

⚠ 격리가 없습니다. 학습 채점에 쓰지 마세요.
   목적은 하나입니다 — 이미지 24 GiB 를 받기 전에, 그리고 컨테이너 런타임이 없는
   자리에서도 **파이프라인 자체가 맞는지** 확인하는 것.

`swe_exec_v2.run_one` 과 같은 순서를 밟고, **판정 부분은 같은 함수를 재사용**합니다
(`_pytest_parse`, `_clean_ids`). ANSI 오채점 같은 함정은 그 함수 안에 있으므로
공유해야 검증에 의미가 있습니다.

    ① git archive <instance_id> | tar -x   → 버그 상태 추출
    ② git archive main -- <test files>     → 테스트 파일 복원
    ③ model.patch 적용 (git apply → patch -p1 --fuzz=5)
    ④ pytest -rA --color=no <F2P + P2P 상위 30>
    ⑤ F2P 전부 PASS ∧ P2P 유지 → resolved

컨테이너판과 다른 점은 **감싸는 것뿐**입니다: singularity exec 대신 로컬 프로세스.
"""
import json, os, shlex, subprocess, sys, tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from swe_exec_v2 import _clean_ids, _pytest_parse          # noqa: E402  (함정 포함부 공유)

PY = os.environ.get("UT_PYTHON", sys.executable)
RUND = os.environ.get("SWE_LOCAL_RUN_DIR", os.path.join("build", "_run_local"))


def _git(args, cwd, timeout=120):
    """autocrlf 를 끄고 부른다.

    켜져 있으면 `git archive` 가 CRLF 로 뱉는데 모델/gold 패치는 LF 라 전부
    `patch_apply_fail` 이 된다. 컨테이너(리눅스)에서는 안 나지만 이 백엔드는
    호스트에서 도는 검증용이라 방어가 필요하다.
    """
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf"] + args,
                          cwd=cwd, capture_output=True, text=True, timeout=timeout,
                          encoding="utf-8", errors="replace")


def run_one_local(inst, patch_str, timeout=300, reverse=False):
    """run_one 과 같은 반환 계약."""
    iid = inst["instance_id"]
    repo = inst.get("local_repo") or os.environ.get("SWE_LOCAL_REPO")
    if not repo or not os.path.isdir(os.path.join(repo, ".git")):
        return {"resolved": False, "err": f"local_repo 없음: {repo}"}

    f2p = inst["FAIL_TO_PASS"]
    p2p = inst.get("PASS_TO_PASS", [])
    if isinstance(f2p, str):
        f2p = json.loads(f2p)
    if isinstance(p2p, str):
        p2p = json.loads(p2p)
    f2p = _clean_ids(f2p)
    p2p = _clean_ids(p2p)[:30]           # 컨테이너판과 동일하게 상위 30개만
    if not f2p:
        return {"resolved": False, "err": "no_valid_f2p"}

    os.makedirs(RUND, exist_ok=True)
    wd = tempfile.mkdtemp(dir=RUND, prefix=iid[:40] + ".")
    tb = os.path.join(wd, "tb")
    os.makedirs(tb, exist_ok=True)

    # ① 버그 브랜치 추출.  git archive | tar 는 파이프 종료코드가 tar 것이라
    #    브랜치 부재를 조용히 넘긴다(키트 §9-2). 그래서 두 단계로 나눈다.
    tar_path = os.path.join(wd, "src.tar")
    r = _git(["archive", "--format=tar", "-o", tar_path, iid], repo)
    if r.returncode != 0:
        return {"resolved": False, "err": f"branch_extract_fail: {r.stderr[-200:]}", "wd": wd}
    subprocess.run(["tar", "-xf", tar_path, "-C", tb], capture_output=True,
                   text=True, encoding="utf-8", errors="replace")

    # ② 테스트 파일을 main 에서 복원
    test_files = sorted({t.split("::")[0] for t in (f2p + p2p)})
    tar2 = os.path.join(wd, "tests.tar")
    r = _git(["archive", "--format=tar", "-o", tar2, "main", "--"] + test_files, repo)
    if r.returncode != 0:
        return {"resolved": False, "err": f"test_restore_fail: {r.stderr[-200:]}", "wd": wd}
    subprocess.run(["tar", "-xf", tar2, "-C", tb], capture_output=True,
                   text=True, encoding="utf-8", errors="replace")

    # ③ 패치 적용
    if (patch_str or "").strip():
        pf = os.path.join(wd, "model.patch")
        with open(pf, "w", encoding="utf-8", newline="\n") as f:
            f.write(patch_str)
        rev = ["-R"] if reverse else []
        a = subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "-v",
                            "--unsafe-paths"] + rev + [pf],
                           cwd=tb, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if a.returncode != 0:
            b = subprocess.run(["patch"] + rev + ["-p1", "--fuzz=5", "-i", pf],
                               cwd=tb, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            if b.returncode != 0:
                return {"resolved": False, "err": "patch_apply_fail", "wd": wd,
                        "log_tail": (a.stderr + b.stdout + b.stderr)[-1500:]}

    # ④ pytest — 컨테이너판과 같은 인자
    tests = [shlex.quote(t) for t in (f2p + p2p)]
    env = dict(os.environ)
    env.update({"PYTHONPATH": tb, "PYTHONDONTWRITEBYTECODE": "1",
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    try:
        p = subprocess.run([PY, "-m", "pytest", "-rA", "--tb=no", "--color=no",
                            "-p", "no:cacheprovider"] + (f2p + p2p),
                           cwd=tb, capture_output=True, text=True,
                           timeout=timeout, env=env,
                           encoding="utf-8", errors="replace")
        out = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return {"resolved": False, "err": "timeout", "wd": wd}

    with open(os.path.join(wd, "out.log"), "w", encoding="utf-8", errors="replace") as f:
        f.write(out)

    # ⑤ 판정 — 컨테이너판과 **같은 파서**(ANSI 선제거 포함)
    f2p_res = _pytest_parse(out, f2p)
    p2p_res = _pytest_parse(out, p2p)
    f2p_ok = all(f2p_res.values()) and len(f2p_res) > 0
    p2p_ok = all(p2p_res.values()) if p2p else True
    return {"resolved": bool(f2p_ok and p2p_ok), "f2p_ok": f2p_ok, "p2p_ok": p2p_ok,
            "n_f2p": sum(f2p_res.values()), "t_f2p": len(f2p),
            "n_p2p": sum(p2p_res.values()), "t_p2p": len(p2p), "err": None, "wd": wd,
            "f2p_fail": [t for t, ok in f2p_res.items() if not ok],
            "p2p_fail": [t for t, ok in p2p_res.items() if not ok],
            "log_tail": out[-2500:]}
