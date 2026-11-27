#!/usr/bin/env bash
# verl 연결 예시 — 그대로 돌리는 게 아니라, 이 데이터셋에 필요한 부분만 보여준다.
# 모델 경로·GPU 수·배치 크기는 그쪽 학습 스크립트 값을 쓰세요.
# verl 버전에 따라 키 이름이 조금씩 다릅니다(rollout.n, custom_reward_function.* 등).
set -euo pipefail

BUNDLE="$(cd "$(dirname "$0")" && pwd)"

# ── 이 데이터셋 때문에 반드시 필요한 것 ─────────────────────────
export RL_INDEX_DIR="$BUNDLE/data/index"     # ★ 없으면 전 인스턴스가 unknown_instance
export UT_PYTHON="${UT_PYTHON:-python3}"     # 단위테스트를 실행할 인터프리터
export T15_UNITTEST_SIF="$BUNDLE/env/t15_unittest.sif"   # 격리 샌드박스
export SWE_DOCKER_ENV="${SWE_DOCKER_ENV:-/scratch/rl/docker-env}"  # SWE 이미지 루트
export SWE_RUN_DIR="$SWE_DOCKER_ENV/_run2"   # 실행 작업공간
export T15_CODE_TIMEOUT=900                  # SWE 1건 상한(초)
export UT_TIMEOUT=10                         # 단위테스트 1건 상한(초)

# 선택 — 응답 길이 감점을 켤 때만
# export T15_OVERLONG_BUFFER=1024
# export T15_OVERLONG_PENALTY=1.0

MODEL="${MODEL:?MODEL=<학습할 모델 경로> 를 지정하세요}"
NGPU="${NGPU:-8}"

# ── 1단계: core 만 (6,678건, 난이도 실측분) ─────────────────────
TRAIN="$BUNDLE/data/parquet/t15_code_rl_core_train.parquet"
VAL="$BUNDLE/data/parquet/t15_code_rl_core_val.parquet"

# ── 2단계: extended 편입 (난이도 측정 후) ───────────────────────
# TRAIN="['$TRAIN','$BUNDLE/data/parquet/t15_code_rl_extended_train.parquet']"

python3 -m verl.trainer.main_ppo \
  algorithm.adv_estimator=grpo \
  \
  data.train_files="$TRAIN" \
  data.val_files="$VAL" \
  data.train_batch_size=64 \
  data.max_prompt_length=32768 \
  data.max_response_length=15360 \
  data.filter_overlong_prompts=True \
  data.truncation=error \
  \
  actor_rollout_ref.model.path="$MODEL" \
  actor_rollout_ref.actor.optim.lr=1e-6 \
  actor_rollout_ref.actor.ppo_mini_batch_size=32 \
  actor_rollout_ref.actor.use_kl_loss=False \
  actor_rollout_ref.rollout.name=vllm \
  actor_rollout_ref.rollout.n=8 \
  actor_rollout_ref.rollout.gpu_memory_utilization=0.6 \
  \
  custom_reward_function.path="$BUNDLE/reward/t15_reward_dispatch.py" \
  custom_reward_function.name=compute_score \
  \
  trainer.n_gpus_per_node="$NGPU" \
  trainer.nnodes=1 \
  trainer.total_epochs=1 \
  trainer.project_name=t15_code_rl \
  trainer.experiment_name=core_n8

# ────────────────────────────────────────────────────────────────
# rollout.n 은 8 이상으로 두세요.
#   p̂ 분포에서 advantage 가 0 이 되는(전부 성공/전부 실패) 그룹 비율:
#     n=4  24.2%   n=8  6.3%   n=16  0.6%
#   n=4 는 배치의 1/4 이 학습 신호 없이 버려집니다.
#
# 배치를 만들 때 infra_excluded == 1 인 행을 빼세요.
#   sif 부재·타임아웃은 모델과 무관한데 0점으로 들어가면
#   "모델이 못 푼다"로 위장되고 난이도 통계까지 오염됩니다.
#   반대로 err_kind 가 invalid_* 인 건 모델 잘못이니 0점으로 남겨야 합니다.
#
# 동시 실행 수 조절:
#   export T15_CODE_CONCURRENCY=32        (기본 24)
#   export T15_CODE_SAMPLE_TIMEOUT=1200   샘플 1건 상한(초)
