#!/usr/bin/env python3
"""실행채점을 비동기 루프에 안전하게 얹는 래퍼.

키트 §7 은 이 네 가지를 "우리가 감쌀 것"으로 두었지만, 없으면 학습이 멈추는
자리라 바로 쓸 수 있는 구현을 같이 둡니다. 이미 감싸는 코드가 있으면 이 파일은
무시하셔도 됩니다.

  ① run_in_executor 래핑
     동기 `subprocess.run` 을 코루틴 안에서 그냥 부르면 **이벤트 루프가 막혀
     동시성이 전멸**합니다. 바깥에서 `asyncio.create_task` 로 감싸도 소용없습니다.
  ② per-sample 타임아웃
     채점 경로(`experimental/reward_loop/reward_manager/naive.py`)에는 타임아웃이
     없습니다. 컨테이너 하나가 매달리면 step 이 영구 정지합니다.
  ③ 동시 실행 수 제한
     `.sif` 실행이 학습 노드 CPU 를 씁니다. 무제한이면 학습 CPU 를 잠식합니다.
  ④ `_run2` 작업 디렉터리 정리
     인스턴스마다 임시 디렉터리가 무한히 쌓입니다.

타임아웃·기동 실패는 **0점이 아니라 `infra_excluded=1`** 로 나갑니다. 0점을 주면
인프라 장애가 "모델이 못 푼다"로 위장됩니다.
"""
import asyncio
import concurrent.futures as _cf
import os
import shutil
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

MAX_CONCURRENCY = int(os.environ.get("T15_CODE_CONCURRENCY", "24"))
SAMPLE_TIMEOUT = float(os.environ.get("T15_CODE_SAMPLE_TIMEOUT", "1200"))
RUN_DIR_TTL = float(os.environ.get("SWE_RUN_TTL_SEC", "7200"))

_POOL = _cf.ThreadPoolExecutor(max_workers=MAX_CONCURRENCY,
                               thread_name_prefix="code-judge")
_SEM = None


def _sem():
    """세마포어는 실행 중인 루프에 묶인다 — 최초 사용 시점에 만든다."""
    global _SEM
    if _SEM is None:
        _SEM = asyncio.Semaphore(MAX_CONCURRENCY)
    return _SEM


def _infra(reason):
    import t15_code_reward as R
    out = dict(R._KEYS)
    out["err_kind"] = reason
    out["infra_excluded"] = 1.0
    return out


async def score_one(data_source, solution_str, ground_truth, extra_info=None, **kw):
    """한 응답 채점 — 스레드풀 + 타임아웃 + 동시성 제한."""
    import t15_code_reward as R
    loop = asyncio.get_running_loop()
    async with _sem():
        fut = loop.run_in_executor(
            _POOL, lambda: R.compute_score_dict(data_source, solution_str,
                                                ground_truth, extra_info, **kw))
        try:
            return await asyncio.wait_for(fut, timeout=SAMPLE_TIMEOUT)
        except asyncio.TimeoutError:
            # 스레드는 계속 돌지만 step 은 진행시킨다. 컨테이너 타임아웃
            # (T15_CODE_TIMEOUT)이 결국 그 스레드를 끝낸다.
            return _infra("infra_timeout")
        except Exception as e:
            return _infra(f"infra_other:{type(e).__name__}")


async def score_batch(rows):
    """rows = [(data_source, solution_str, ground_truth, extra_info), ...]"""
    return await asyncio.gather(*(score_one(*r) for r in rows))


def cleanup_run_dir(root=None, ttl=None):
    """`_run2` 아래 오래된 인스턴스 임시 디렉터리를 지운다 (④).

    step 훅이나 cron 에서 주기적으로 부르세요. 안 지우면 인스턴스마다 쌓입니다.
    """
    root = root or os.environ.get(
        "SWE_RUN_DIR", os.path.join(os.environ.get("SWE_DOCKER_ENV", "/scratch/rl/docker-env"),
                                    "_run2"))
    ttl = RUN_DIR_TTL if ttl is None else ttl
    if not os.path.isdir(root):
        return 0
    now, n = time.time(), 0
    for name in os.listdir(root):
        p = os.path.join(root, name)
        try:
            if os.path.isdir(p) and now - os.path.getmtime(p) > ttl:
                shutil.rmtree(p, ignore_errors=True)
                n += 1
        except OSError:
            pass
    return n


if __name__ == "__main__":
    # 스모크: 동시성 제한과 타임아웃이 실제로 동작하는지
    import json

    idx = os.path.join(_HERE, "..", "data", "index", "t15_code_unittest.full.jsonl")
    rows = []
    with open(idx, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if (d.get("reference_solution") or "").strip():
                rows.append(("t15_unittest_impl",
                             "```python\n" + d["reference_solution"] + "\n```",
                             d["instance_id"],
                             {"instance_id": d["instance_id"],
                              "valid_response_length": 100,
                              "max_response_length": 15360}))
            if len(rows) >= int(os.environ.get("N", "12")):
                break
    t0 = time.time()
    res = asyncio.run(score_batch(rows))
    el = time.time() - t0
    ok = sum(1 for r in res if r["score"] >= 0.999)
    print(f"{len(rows)}건 동시 채점 {el:.1f}s (동시성 {MAX_CONCURRENCY})")
    print(f"  만점 {ok}/{len(rows)}  인프라제외 {sum(1 for r in res if r['infra_excluded'])}")
    print(f"  키 집합 종류 {len({tuple(sorted(r)) for r in res})} (1이어야 정상)")
