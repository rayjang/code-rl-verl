#!/usr/bin/env bash
# 서버 이관 직후 점검 — 지금 무엇이 돌고 무엇이 안 도는지 알려준다.
# 아무것도 고치지 않는다. 읽기만 한다.
#
#   bash preflight.sh
#
# 종료코드 0 = 단위테스트 트랙(96.8%)을 바로 학습에 연결할 수 있음.

set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

PASS=0; WARN=0; FAIL=0
ok()   { printf '  [ OK ] %s\n' "$*"; PASS=$((PASS+1)); }
warn() { printf '  [WARN] %s\n' "$*"; WARN=$((WARN+1)); }
bad()  { printf '  [FAIL] %s\n' "$*"; FAIL=$((FAIL+1)); }
hdr()  { printf '\n== %s\n' "$*"; }

PY="${RL_PYTHON:-python3}"
command -v "$PY" >/dev/null 2>&1 || PY=python

echo "rl_code_v1 preflight   ($(date '+%Y-%m-%d %H:%M'))"
echo "위치: $HERE"

# ── 1. 파이썬 ────────────────────────────────────────────────────
hdr "1. 파이썬"
if command -v "$PY" >/dev/null 2>&1; then
  V="$("$PY" -c 'import sys;print("%d.%d.%d"%sys.version_info[:3])' 2>/dev/null)"
  case "$V" in
    3.9*|3.1[0-9]*) ok "$PY $V" ;;
    "")             bad "$PY 실행 실패" ;;
    *)              warn "$PY $V — 3.9+ 권장" ;;
  esac
else
  bad "python3 없음. RL_PYTHON 으로 지정하세요"
fi

for m in pyarrow pytest; do
  if "$PY" -c "import $m" 2>/dev/null; then ok "$m 있음"; else
    [ "$m" = pytest ] && bad "pytest 없음 — pytest 하네스 6,562건이 전부 오채점됩니다" \
                       || warn "$m 없음 — parquet 을 못 읽습니다"
  fi
done

if [ -x env/ut_python_sif.sh ]; then
  ok "env/ut_python_sif.sh 실행권한 있음"
else
  warn "env/ut_python_sif.sh 에 실행권한 없음 (zip 이 잃어버림)"
  warn "  chmod +x preflight.sh verl_example.sh env/*.sh env/*.py harness/*.py"
fi

# ── 2. 데이터 ────────────────────────────────────────────────────
hdr "2. 데이터"
for f in data/index/t15_code_swesmith.full.jsonl \
         data/index/t15_code_unittest.full.jsonl \
         data/index/t15_code_unittest_ext.full.jsonl; do
  if [ -s "$f" ]; then ok "$(printf '%7d행  %s' "$(wc -l < "$f")" "$f")"
  else bad "없음: $f"; fi
done
for f in data/parquet/*.parquet; do
  [ -s "$f" ] && ok "$(ls -lh "$f" | awk '{print $5"  "$9}')" || bad "parquet 없음"
done

# ── 3. 오프라인 하네스 (환경 없이 도는 검사) ────────────────────
hdr "3. 보상 계약·사다리 (오프라인)"
if OUT="$(RL_INDEX_DIR="$HERE/data/index" "$PY" harness/t15_code_harness.py 2>&1)"; then
  echo "$OUT" | tail -2 | sed 's/^/  /'
  echo "$OUT" | grep -q "통과" && ok "계약 3불변식 + 사다리 단조성" || bad "하네스 실패"
else
  bad "하네스 실행 실패"; echo "$OUT" | tail -12 | sed 's/^/       /'
fi

# ── 4. 단위테스트 트랙 실제 실행 ────────────────────────────────
hdr "4. 단위테스트 트랙 실행 (22,391건 / 전체의 96.8%)"
UT_SIF="${T15_UNITTEST_SIF:-$HERE/env/t15_unittest.sif}"
if [ -f "$UT_SIF" ] && { command -v apptainer >/dev/null 2>&1 || command -v singularity >/dev/null 2>&1; }; then
  ok "샌드박스 이미지 있음: $UT_SIF"
  UTPY="$HERE/env/ut_python_sif.sh"          # 컨테이너 안에서 실행
  export T15_UNITTEST_SIF="$UT_SIF"
else
  warn "샌드박스 이미지 없음 ($UT_SIF) — 격리 없이 호스트 파이썬으로 검사합니다"
  warn "  모델 코드를 호스트에서 그대로 실행하는 것이므로 학습에는 쓰지 마세요."
  warn "  빌드:  cd env && apptainer build t15_unittest.sif unittest.def"
  UTPY="$PY"
fi
if OUT="$(RL_INDEX_DIR="$HERE/data/index" UT_PYTHON="$UTPY" MODE=exec TRACK=unittest N=20 \
          "$PY" harness/t15_code_harness.py 2>&1)"; then
  echo "$OUT" | grep -E '^\[(OK|FAIL)' | head -4 | sed 's/^/  /'
  echo "$OUT" | grep -q "통과" && ok "gold 통과 / 빈응답 미달 — 채점이 정상입니다" \
                              || bad "실행 채점 이상"
else
  bad "실행 하네스 실패"; echo "$OUT" | tail -12 | sed 's/^/       /'
fi

# ── 5. SWE 트랙 (751건 / 3.2%) ──────────────────────────────────
hdr "5. SWE 트랙 (751건 / 3.2%)"
if command -v apptainer >/dev/null 2>&1 || command -v singularity >/dev/null 2>&1; then
  ok "apptainer/singularity 있음"
else
  warn "apptainer 없음 — SWE 트랙 751건을 못 돌립니다 (단위테스트는 영향 없음)"
fi
SIFDIR="${SWE_DOCKER_ENV:-/scratch/rl/docker-env}/swe_smith"
N_SIF=$(ls "$SIFDIR"/*.sif 2>/dev/null | wc -l)
N_NEED=$(wc -l < data/index/images_t15_code_swesmith.txt 2>/dev/null || echo 19)
if [ "$N_SIF" -ge "$N_NEED" ]; then ok "저장소 이미지 $N_SIF/$N_NEED"
elif [ "$N_SIF" -gt 0 ]; then warn "저장소 이미지 $N_SIF/$N_NEED — 일부만 있습니다"
else warn "저장소 이미지 0/$N_NEED  ($SIFDIR)"
     warn "  DEST=<큰볼륨경로> bash env/bootstrap_swe.sh   (36-60 GiB, 인덱스 경로 치환까지 자동)"
fi

# ── 요약 ────────────────────────────────────────────────────────
hdr "요약"
printf '  OK %d · WARN %d · FAIL %d\n\n' "$PASS" "$WARN" "$FAIL"
if [ "$FAIL" -eq 0 ]; then
  echo "  단위테스트 트랙(22,391건)은 지금 바로 학습에 연결할 수 있습니다."
  echo "    export UT_PYTHON=$HERE/env/ut_python_sif.sh   # 컨테이너 격리 (권장)"
  echo "  SWE 트랙 751건은 이미지를 받은 뒤 다음으로 확인하세요:"
  echo "    RL_INDEX_DIR=$HERE/data/index MODE=exec TRACK=swe N=2 $PY harness/t15_code_harness.py"
  exit 0
else
  echo "  FAIL 을 먼저 해결하세요. 위 항목별 안내를 보시면 됩니다."
  exit 1
fi
