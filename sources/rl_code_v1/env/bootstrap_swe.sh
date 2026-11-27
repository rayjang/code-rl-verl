#!/usr/bin/env bash
# 빈 리눅스 서버 → 검증된 .sif 까지 한 번에.
#
#   bash rl_v1/env/bootstrap_swe.sh
#   DEST=/data/docker-env JOBS=4 bash rl_v1/env/bootstrap_swe.sh
#   SKIP_PULL=1 bash rl_v1/env/bootstrap_swe.sh      # 이미 받았으면 검증만
#
# 단계
#   0. 사전 점검 (apptainer/singularity, 디스크, 네트워크)
#   1. 이미지 19종이 레지스트리에 실제로 있는지 확인   ← pull 전에 거른다
#   2. pull → .sif  (이어받기 지원)
#   3. 인덱스의 sif 경로를 실제 위치로 치환
#   4. gold → resolved / empty → not resolved 실행 검증
#
# 필요 디스크: 압축 24 GiB, .sif 약 36~60 GiB. 여유 80 GiB 를 권장한다.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
DEST="${DEST:-/scratch/rl/docker-env}"
SIF_DIR="$DEST/swe_smith"
PY="${PY:-python3}"
N_VERIFY="${N_VERIFY:-5}"
NEED_GIB="${NEED_GIB:-80}"

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
die() { printf '\033[31m실패: %s\033[0m\n' "$*" >&2; exit 1; }

say "0. 사전 점검"
SING="${SING:-$(command -v apptainer || command -v singularity || true)}"
if [[ -z "$SING" ]]; then
  cat >&2 <<'EOF'
apptainer/singularity 가 없습니다. 설치 후 다시 실행하세요.

  # Ubuntu/Debian (root 필요)
  sudo apt-get update && sudo apt-get install -y apptainer
  # 또는 릴리스 deb
  #   https://github.com/apptainer/apptainer/releases

  # root 가 없다면 — conda 로도 됩니다
  conda install -c conda-forge apptainer

  # HPC 라면 보통 모듈로 있습니다
  module avail singularity && module load singularity/4.3.4
EOF
  die "컨테이너 런타임 없음"
fi
echo "  런타임 : $SING ($("$SING" --version 2>&1 | head -1))"
echo "  파이썬 : $($PY --version 2>&1)"

mkdir -p "$SIF_DIR" || die "$SIF_DIR 생성 불가"
AVAIL=$(df -BG --output=avail "$SIF_DIR" 2>/dev/null | tail -1 | tr -dc '0-9' || echo 0)
echo "  여유공간: ${AVAIL} GiB (권장 ${NEED_GIB} GiB)"
[[ "${AVAIL:-0}" -lt "$NEED_GIB" ]] && echo "  ⚠ 공간이 빠듯합니다. DEST 를 큰 볼륨으로 지정하세요."

say "1. 이미지 목록 검증 (레지스트리 조회 — pull 전에 오타를 거른다)"
LIST="$ROOT/data/index/images_t15_code_swesmith.txt"
[[ -f "$LIST" ]] || die "이미지 목록 없음: $LIST"
if ! LIST="$LIST" OUT="$ROOT/data/index/images_manifest.json" \
     $PY "$ROOT/../build/verify_images.py" 2>/dev/null; then
  echo "  (verify_images.py 미포함 — 목록 $(grep -c . "$LIST")종을 그대로 진행)"
fi

if [[ "${SKIP_PULL:-0}" != "1" ]]; then
  say "2. 이미지 pull → .sif"
  DEST="$SIF_DIR" LIST="$LIST" SING="$SING" bash "$HERE/pull_swesmith_images.sh" \
    || die "pull 실패 — 재실행하면 이어받습니다"
else
  say "2. pull 건너뜀 (SKIP_PULL=1)"
fi

say "3. 인덱스 sif 경로 치환"
RL_SIF_ROOT="$DEST" CHECK=1 $PY "$HERE/retarget_sif_paths.py" || die "경로 치환 실패"

say "4. 실행 검증 (gold → resolved / empty → not)"
export SWE_DOCKER_ENV="$DEST"
export SWE_RUN_DIR="$DEST/_run2"
export SINGULARITY_BIN="$SING"
MODE=exec TRACK=swe N="$N_VERIFY" $PY "$ROOT/harness/t15_code_harness.py"
rc=$?

echo
if [[ $rc -eq 0 ]]; then
  printf '\033[32m완료 — 학습에 연결 가능합니다.\033[0m\n'
  echo "  custom_reward_function.path=$ROOT/reward/t15_reward_dispatch.py"
  echo "  custom_reward_function.name=compute_score"
else
  cat >&2 <<EOF

검증 실패. 이 순서로 확인하세요.

 1) gold 가 resolved=False 인데 err='' 이면 → **패치 방향**입니다.
    이 데이터셋의 gold_patch 는 수정 방향(reverse=False)이고,
    참고 키트의 patch 는 버그 주입 방향(reverse=True)입니다. 섞이면 조용히 0점입니다.
 2) err='sif 없음' 이면 → 3단계 경로 치환이 안 됐습니다.
      RL_SIF_ROOT=$DEST CHECK=1 $PY $HERE/retarget_sif_paths.py
 3) err='branch_extract_fail' 이면 → 이미지의 브랜치가 instance_id 와 안 맞습니다.
      $SING exec $SIF_DIR/<image>.sif git -C /testbed branch -a | head
 4) gold 가 전부 통과인데 F2P 개수가 0 이면 → 테스트 파일 복원 실패입니다.
EOF
fi
exit $rc
