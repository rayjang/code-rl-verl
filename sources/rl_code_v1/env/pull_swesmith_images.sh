#!/usr/bin/env bash
# SWE 트랙 컨테이너 이미지 내려받기.
#
# 이미지는 Docker Hub 공개본(`jyangballin/swesmith.*`, SWE-smith 원저자 계정)이라
# .sif 파일 자체를 옮길 필요가 없다. 목록 + 이 스크립트면 된다.
#
# 이 데이터셋은 이미지 19종만 쓴다(키트의 90종과는 15종만 겹친다).
# 저장소당 이미지 1개 · 인스턴스별 git 브랜치라는 SWE-smith 규칙을 그대로 따른다:
#   image  jyangballin/swesmith.x86_64.<repo_tag>
#   branch origin/<instance_id>          ← 버그 상태
#   main                                 ← 클린 상태(테스트 파일 복원용)
#
#   ./pull_swesmith_images.sh                 # 기본 위치
#   DEST=/scratch/rl/docker-env ./pull_swesmith_images.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIST="${LIST:-$HERE/../data/index/images_t15_code_swesmith.txt}"
DEST="${DEST:-/scratch/rl/docker-env/swe_smith}"
SING="${SING:-$(command -v apptainer || command -v singularity || echo singularity)}"

[[ -f "$LIST" ]] || { echo "이미지 목록 없음: $LIST" >&2; exit 1; }
mkdir -p "$DEST"

total=$(grep -cve '^\s*$' "$LIST")
echo "이미지 $total 종 -> $DEST"
echo "실행 바이너리: $SING"
i=0; skipped=0; failed=0
while read -r img; do
  [[ -z "$img" ]] && continue
  i=$((i+1))
  # docker://<image_name> -> <basename>.sif   (SWE_EXEC_PATHS.md §2 규칙)
  sif="$DEST/${img##*/}.sif"
  sif="${sif//:/_}"
  if [[ -s "$sif" ]]; then
    echo "[$i/$total] skip (이미 있음) ${sif##*/}"
    skipped=$((skipped+1)); continue
  fi
  echo "[$i/$total] pull $img"
  if ! "$SING" pull --force "$sif" "docker://$img"; then
    echo "  ⚠ 실패: $img" >&2
    failed=$((failed+1))
    rm -f "$sif"
  fi
done < "$LIST"

echo
echo "완료: 신규 $((i-skipped-failed)) / 건너뜀 $skipped / 실패 $failed"
[[ $failed -eq 0 ]] || { echo "실패분은 재실행하면 이어받는다." >&2; exit 1; }

echo
echo "다음 단계 — 인덱스의 sif 경로를 실제 위치로 맞춘다:"
echo "  RL_SIF_ROOT=$(dirname "$DEST") python $HERE/retarget_sif_paths.py"
