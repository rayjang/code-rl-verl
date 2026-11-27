#!/usr/bin/env python3
"""인덱스의 `sif` 경로를 실제 내려받은 위치로 치환한다.

키트가 경고한 그대로다 — 인덱스의 `sif` 는 만든 쪽 클러스터의 절대경로라,
받는 쪽 경로가 다르면 전 인스턴스가 `err="sif 없음"` 으로 떨어진다.
그 오류는 인프라 실패로 분류돼 보상에서 제외되므로 학습이 **조용히 멈춘다**.

    RL_SIF_ROOT=/scratch/rl/docker-env python retarget_sif_paths.py
    RL_SIF_ROOT=... CHECK=1 python retarget_sif_paths.py   # 존재 여부까지 확인
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.environ.get("RL_INDEX_DIR", os.path.join(HERE, "..", "data", "index"))
ROOT = os.environ.get("RL_SIF_ROOT")
CHECK = os.environ.get("CHECK") == "1"

if not ROOT:
    sys.exit("RL_SIF_ROOT 를 지정할 것 (예: /scratch/rl/docker-env)")

for tag in ("t15_code_swesmith", "t15_code_r2e"):
    p = os.path.join(IDX, f"{tag}.learnable.jsonl")
    if not os.path.exists(p):
        continue
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    missing = 0
    for r in rows:
        backend = r.get("exec_backend", "swe_smith")
        base = r["image_name"].rsplit("/", 1)[-1].replace(":", "_") + ".sif"
        r["sif"] = os.path.join(ROOT, backend, base).replace("\\", "/")
        if CHECK and not os.path.exists(r["sif"]):
            missing += 1
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{tag}: {len(rows):,}행 경로 갱신 -> {ROOT}/<backend>/")
    if CHECK:
        print(f"  실제 파일 없음: {missing:,}건" + ("  ← pull 먼저" if missing else "  (전부 존재)"))
