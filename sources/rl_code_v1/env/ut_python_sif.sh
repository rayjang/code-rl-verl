#!/usr/bin/env bash
# UT_PYTHON 대체 — 모델이 만든 코드를 컨테이너 안에서 실행한다.
#
#   export T15_UNITTEST_SIF=/path/to/t15_unittest.sif
#   export UT_PYTHON=$PWD/env/ut_python_sif.sh
#
# 왜 래퍼가 필요한가 — unittest_exec.py 는 UT_PYTHON 을 **실행파일 하나**로 보고
# subprocess([PY, "-c", ...]) 로 부른다. "apptainer exec ... python3" 같은
# 여러 토큰을 넣을 수 없어서, 그 조립을 이 스크립트가 대신한다.
#
# 격리: 네트워크 차단(--net --network=none), 홈 미마운트(--no-home),
#       호스트 환경변수 차단(--cleanenv). 작업 디렉터리(호출측이 만든 임시
#       디렉터리)만 바인드한다.
#
# ⚠ 이 스크립트는 Windows 개발 환경에서 작성돼 apptainer 로 실제 실행 검증을
#   하지 못했습니다. 서버에서 preflight.sh 로 먼저 확인하세요.
set -euo pipefail

: "${T15_UNITTEST_SIF:?T15_UNITTEST_SIF 에 .sif 경로를 지정하세요}"

BIN="$(command -v apptainer || command -v singularity || true)"
[ -n "$BIN" ] || { echo "apptainer/singularity 없음" >&2; exit 127; }

exec "$BIN" exec \
  --no-home --cleanenv --net --network=none \
  --bind "$PWD" --pwd "$PWD" \
  "$T15_UNITTEST_SIF" python3 "$@"
