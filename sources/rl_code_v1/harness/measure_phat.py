#!/usr/bin/env python3
"""SWE 트랙 p̂ 실측 — 추정 난이도를 측정값으로 교체한다.

SWE 인덱스의 `p_hat` 은 LLM judge 난이도를 매핑한 **추정치**입니다
(`p_hat_source="judge_label_mapped"`). 실행 환경이 준비되면 정책 모델로 k회
롤아웃해 실제 통과율로 갈아끼우세요. 단위테스트 트랙은 이미 실측값이라 대상이
아닙니다.

    ROLLOUT_CMD='python my_rollout.py --instance {instance_id} --n {k}' \
    K=8 python measure_phat.py

`ROLLOUT_CMD` 는 인스턴스 하나에 대해 **응답 k개**를 JSON 배열로 stdout 에
내보내면 됩니다. 지정하지 않으면 gold/empty 정오 분리만 확인하고 끝냅니다.

측정 후 인덱스의 다음 필드가 갱신됩니다:
    p_hat · p_hat_source · difficulty_0_10 · difficulty_band
"""
import json, os, subprocess, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..", "reward")))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

IDX = os.environ.get("RL_INDEX_DIR", os.path.abspath(os.path.join(_HERE, "..", "data", "index")))
os.environ.setdefault("RL_INDEX_DIR", IDX)
K = int(os.environ.get("K", "8"))
CMD = os.environ.get("ROLLOUT_CMD", "")
TAG = os.environ.get("TAG", "t15_code_swesmith")
LIMIT = int(os.environ.get("LIMIT", "0"))
BAND = (0.20, 0.80)

from t15_code_judge import judge                                  # noqa: E402


def rollouts(iid):
    cmd = CMD.format(instance_id=iid, k=K)
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=3600)
    try:
        v = json.loads(p.stdout)
        return v if isinstance(v, list) else [str(v)]
    except Exception:
        print(f"    [warn] {iid}: 롤아웃 출력 파싱 실패 — 건너뜀", flush=True)
        return []


def main():
    path = os.path.join(IDX, f"{TAG}.learnable.jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    if LIMIT:
        rows = rows[:LIMIT]
    print(f"{TAG}: {len(rows):,}건, k={K}")

    if not CMD:
        print("ROLLOUT_CMD 미지정 — gold/empty 정오 분리만 확인합니다.\n")
        ok = 0
        for r in rows[:LIMIT or 10]:
            g = judge(r["instance_id"], "")          # gold 는 full 레코드에서 판정기가 읽는다
            print(f"  {r['instance_id'][:52]:52s} empty resolved={g.get('resolved')} err={g.get('err')!r}")
            ok += not g.get("resolved")
        print(f"\nempty → not resolved: {ok}/{min(len(rows), LIMIT or 10)}")
        return 0

    changed = 0
    for i, r in enumerate(rows, 1):
        iid = r["instance_id"]
        resp = rollouts(iid)
        if not resp:
            continue
        n_ok = sum(1 for s in resp if judge(iid, s).get("resolved"))
        p = n_ok / len(resp)
        r["p_hat"] = round(p, 4)
        r["p_hat_source"] = f"measured_rollout(n={len(resp)},k={K})"
        r["difficulty_0_10"] = int(round(10 * (1 - p)))
        r["difficulty_band"] = "learnable" if BAND[0] <= p <= BAND[1] else "out_of_band"
        changed += 1
        if i % 20 == 0:
            print(f"  {i}/{len(rows)}  최근 {iid[:40]} p̂={p:.2f}", flush=True)

    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    band = sum(1 for r in rows if r["difficulty_band"] == "learnable")
    print(f"\n{changed:,}건 갱신 -> {path}")
    print(f"학습가능 밴드[{BAND[0]}, {BAND[1]}]: {band:,}/{len(rows):,}")
    print("밴드 밖 인스턴스는 학습 믹스에서 빼는 것을 권합니다 (신호가 거의 없습니다).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
