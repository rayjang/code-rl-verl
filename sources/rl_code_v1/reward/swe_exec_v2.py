#!/usr/bin/env python3
"""swe_gym/swe_smith 실행채점 — generic pytest 러너 (swebench spec 불필요).

swe_verified용 swe_exec.py와 달리 공식 MAP_REPO_VERSION_TO_SPECS가 없는
데이터셋용. 이미지가 이미 설치완료(eval image) 전제, pytest -rA 출력 파싱.

  run_one(kind, instance, patch_str, timeout=900) -> dict
    kind='gym'  : /testbed=base_commit 상태. model patch 적용 → test_patch 적용
                  → pytest F2P+P2P → F2P 전부 PASS & P2P 유지 = resolved
    kind='smith': /testbed=main. git checkout origin/<iid>(버그상태) → model patch
                  적용 → pytest F2P+P2P → 동일 판정
검증: gold patch→resolved=True / 빈 patch→False (smoke_v2 로그 참조)
"""
import json, os, subprocess, tempfile, shlex, re

# ── 경로를 env 로 덮을 수 있게 바꾼 것 외에는 키트 원본(ANSI 수정본) 그대로다.
#    원본은 만든 쪽 클러스터 절대경로가 박혀 있어 다른 환경에서는 전부
#    err="sif 없음" 이 되고, 그건 인프라 실패로 분류돼 학습이 조용히 멈춘다.
import shutil as _shutil

SING = (os.environ.get("SINGULARITY_BIN")
        or _shutil.which("apptainer") or _shutil.which("singularity")
        or "/apps/applications/singularity/4.3.4/bin/singularity")
D = os.environ.get("SWE_DOCKER_ENV", "/scratch/rl/docker-env")
RUND = os.environ.get("SWE_RUN_DIR", f"{D}/_run2")

def _sif(kind, iid):
    if kind == "smith":
        # image_name 필드가 정확: swesmith.x86_64.<repo tag>
        return None  # caller가 image_name으로 지정
    return f"{D}/swe_gym/{iid.replace('__','_1776_').lower()}.sif"

def _clean_ids(ids):
    """데이터 결함 보정: 파라미터 내 공백으로 쪼개진 id 파편 제거 +
    잘린 파라미터(`...[('xlrd',`)는 함수 레벨로 절단. 중복 제거."""
    out = []
    for t in ids:
        if "::" not in t:
            continue  # split 파편 (id의 뒷조각)
        if "[" in t and not t.endswith("]"):
            t = t.split("[", 1)[0]  # 잘린 파라미터 → 함수 레벨(전 파라미터 통과 요구)
        if t not in out:
            out.append(t)
    return out

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _pytest_parse(out, test_ids):
    """pytest -rA 요약에서 test_id별 판정. 함수레벨 id는 매칭되는 전 파라미터가
    PASSED여야 통과로 간주(보수적).

    ⚠ 2026-08-24 실증: 저장소 설정(pyproject의 addopts 등)이 색상을 강제하면 요약이
      `\x1b[32mPASSED\x1b[0m tests/...::\x1b[1mname\x1b[0m` 형태로 나온다.
      `^(PASSED|...)` 정규식이 이스케이프 때문에 **전부 불일치** → 전 테스트가
      실패로 집계되고 gold patch조차 resolved=False가 된다(원본 0건 / 제거 후 147건).
      실행·pytest는 정상이라 err=None으로 나와 **조용한 오채점**이 된다. 반드시 선제거.
    """
    out = _ANSI.sub("", out)
    res = {}
    for line in out.splitlines():
        m = re.match(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\s+(\S+)", line.strip())
        if m:
            res[m.group(2)] = m.group(1)
    got = {}
    for t in test_ids:
        matches = [s for k, s in res.items()
                   if k == t or k.startswith(t + "[") or k.startswith(t + "::")]
        got[t] = len(matches) > 0 and all(v == "PASSED" for v in matches)
    return got

def run_one(kind, inst, patch_str, timeout=900, sif=None, reverse=False):
    iid = inst["instance_id"]
    f2p = inst["FAIL_TO_PASS"]; p2p = inst.get("PASS_TO_PASS", [])
    if isinstance(f2p, str): f2p = json.loads(f2p)
    if isinstance(p2p, str): p2p = json.loads(p2p)
    f2p = _clean_ids(f2p)
    p2p = _clean_ids(p2p)[:30]  # 시간 절약: P2P는 상위 30개만 회귀 확인
    if not f2p:
        return {"resolved": False, "err": "no_valid_f2p"}
    sif = sif or _sif(kind, iid)
    if not sif or not os.path.exists(sif):
        return {"resolved": False, "err": f"sif 없음: {sif}"}
    os.makedirs(RUND, exist_ok=True)
    wd = tempfile.mkdtemp(dir=RUND, prefix=iid[:40] + ".")
    open(f"{wd}/model.patch", "w").write(patch_str or "")
    if kind == "gym":
        open(f"{wd}/test.patch", "w").write(inst.get("test_patch") or "")
    tests = " ".join(shlex.quote(t) for t in (f2p + p2p))
    binds = ["--bind", f"{wd}:/wd"]
    for _extra in filter(None, os.environ.get("SWE_EXTRA_BINDS", "").split(",")):
        binds += ["--bind", _extra]
    if kind == "smith":
        # smith 이미지 /testbed는 root소유(overlay 쓰기불가) → 2-pass:
        #   pass1(RO): 인스턴스 브랜치(버그상태)를 /wd/tb로 추출
        #   pass2: /wd/tb를 /testbed에 bind → 쓰기 가능
        os.makedirs(f"{wd}/tb", exist_ok=True)
        # F2P/P2P 테스트 파일은 브랜치에서 의도적으로 제거됨 → main에서 복원
        test_files = sorted({t.split("::")[0] for t in (f2p + p2p)})
        tf_args = " ".join(shlex.quote(t) for t in test_files)
        try:
            r1 = subprocess.run(
                [SING, "exec", "--bind", f"{wd}:/wd", sif, "bash", "-c",
                 f"cd /testbed && git archive origin/{shlex.quote(iid)} | tar -x -C /wd/tb && "
                 f"git archive main -- {tf_args} | tar -x -C /wd/tb"],
                capture_output=True, text=True, timeout=300)
            if r1.returncode != 0:
                return {"resolved": False, "err": f"branch_extract_fail: {r1.stderr[-200:]}", "wd": wd}
        except subprocess.TimeoutExpired:
            return {"resolved": False, "err": "extract_timeout", "wd": wd}
        binds += ["--bind", f"{wd}/tb:/testbed"]
    test_patch_apply = ("git apply -v /wd/test.patch 2>/dev/null || patch -p1 --fuzz=5 -i /wd/test.patch"
                        if kind == "gym" else "true")
    runner = f"""#!/bin/bash
set -x
source /opt/miniconda3/bin/activate testbed 2>/dev/null || export PATH=/opt/miniconda3/envs/testbed/bin:$PATH
cd /testbed
if [ -s /wd/model.patch ]; then
  git apply {"-R " if reverse else ""}-v --unsafe-paths /wd/model.patch 2>/dev/null || patch {"-R " if reverse else ""}-p1 --fuzz=5 -i /wd/model.patch || echo PATCH_APPLY_FAIL
fi
{test_patch_apply}
python -m pytest -rA --tb=no --color=no -p no:cacheprovider {tests} 2>&1
"""
    open(f"{wd}/runner.sh", "w").write(runner)
    try:
        r = subprocess.run(
            [SING, "exec", "--writable-tmpfs"] + binds + [sif, "bash", "/wd/runner.sh"],
            capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return {"resolved": False, "err": "timeout", "wd": wd}
    open(f"{wd}/out.log", "w").write(out)
    if "PATCH_APPLY_FAIL" in out:
        return {"resolved": False, "err": "patch_apply_fail", "wd": wd,
                "log_tail": out[-1500:]}
    f2p_res = _pytest_parse(out, f2p)
    p2p_res = _pytest_parse(out, p2p)
    f2p_ok = all(f2p_res.values()) and len(f2p_res) > 0
    p2p_ok = all(p2p_res.values()) if p2p else True
    # repair 피드백용 상세(비파괴 추가): 실패 테스트·회귀·로그 tail
    f2p_fail = [t for t, ok in f2p_res.items() if not ok]
    p2p_fail = [t for t, ok in p2p_res.items() if not ok]
    return {"resolved": bool(f2p_ok and p2p_ok), "f2p_ok": f2p_ok, "p2p_ok": p2p_ok,
            "n_f2p": sum(f2p_res.values()), "t_f2p": len(f2p),
            "n_p2p": sum(p2p_res.values()), "t_p2p": len(p2p), "err": None, "wd": wd,
            "f2p_fail": f2p_fail, "p2p_fail": p2p_fail, "log_tail": out[-2500:]}

if __name__ == "__main__":
    import sys
    # 스모크: gold→True, empty→False
    for kind, rec, sifkey in (("smith", "smoke_smith.json", "image_name"), ("gym", "smoke_gym.json", None)):
        inst = json.load(open(f"{RUND}/{rec}"))
        sif = f"{D}/swe_smith/{inst['image_name'].rsplit('/',1)[-1]}.sif" if sifkey else None
        for label, patch in (("gold", inst["patch"]), ("empty", "")):
            # smith 레코드 patch는 버그주입(clean→bug) 방향 → gold fix = 역적용(-R)
            rev = (kind == "smith" and label == "gold")
            r = run_one(kind, inst, patch, sif=sif, reverse=rev)
            print(f"[{kind}/{label}] {inst['instance_id']}: resolved={r['resolved']} "
                  f"(f2p {r.get('n_f2p')}/{r.get('t_f2p')}, p2p {r.get('n_p2p')}/{r.get('t_p2p')}, err={r.get('err')})")
