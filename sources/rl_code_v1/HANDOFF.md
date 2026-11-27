# rl_code_v1 — 서버 이관 안내

verl 로 코드 RL 을 돌리는 데 필요한 것이 이 디렉터리 안에 전부 있습니다.
**단, 컨테이너 이미지는 없습니다**(용량 문제 — 아래 §2).

```bash
unzip rl_code_v1.zip && cd rl_code_v1
chmod +x preflight.sh verl_example.sh env/*.sh env/*.py harness/*.py   # zip 이 실행권한을 잃었다면
bash preflight.sh          # ← 먼저 이것부터. 지금 뭐가 되고 뭐가 안 되는지 알려줍니다.
```

---

## 1. 지금 당장 되는 것 / 준비가 필요한 것

| 트랙 | 인스턴스 | 비중 | 필요한 것 |
|---|--:|--:|---|
| **단위테스트** | 22,391 | **96.8%** | 파이썬 + pytest. **컨테이너 없이도 채점은 됩니다** |
| SWE 저장소 패치 | 751 | 3.2% | apptainer + 저장소 이미지 19종 (36–60 GiB) |

> **핵심**: 이미지를 하나도 안 받아도 **96.8% 는 오늘 바로 학습에 붙일 수 있습니다.**
> SWE 751건만 이미지를 기다립니다.

다만 격리는 별개 문제입니다. 아래 §2 를 보세요.

---

## 2. 왜 .sif 가 zip 에 없나

| 이미지 | 크기 | 어떻게 |
|---|--:|---|
| 단위테스트 샌드박스 1종 | ~300 MB | **서버에서 직접 빌드** (`env/unittest.def`, 5분) |
| SWE 저장소 이미지 19종 | 압축 24 GiB → sif 36–60 GiB | Docker Hub 에서 받기 (`env/bootstrap_swe.sh`) |

둘 다 이 zip 에 담을 수 없는 크기이고, 애초에 Windows 에서는 빌드가 안 됩니다.
대신 **정의 파일과 자동화 스크립트를 넣었습니다.** 이미지 19종이 Hub 에 실제로
존재하는지는 Docker 없이 API 로 전수 확인해뒀습니다(`env/verify_images.py`).

### 단위테스트 샌드박스 (권장 — 먼저 하세요)

```bash
cd env && apptainer build t15_unittest.sif unittest.def && cd -
export T15_UNITTEST_SIF=$PWD/env/t15_unittest.sif
export UT_PYTHON=$PWD/env/ut_python_sif.sh      # ★ 컨테이너 안에서 실행
```

**`UT_PYTHON` 을 이 래퍼로 지정하지 않으면 모델이 만든 코드가 학습 노드에서
그대로 실행됩니다.** `unittest_exec.py` 는 rlimit 과 타임아웃만 걸 뿐,
네트워크 차단·파일시스템 격리는 컨테이너가 담당합니다. 채점 자체는 래퍼 없이도
정상 동작하므로 **조용히 격리 없이 돌아갈 수 있습니다** — 이게 이 번들에서 가장
놓치기 쉬운 지점입니다.

### SWE 저장소 이미지

```bash
DEST=/scratch/rl/docker-env bash env/bootstrap_swe.sh      # 받기 + 경로치환 + 검증
```

인덱스의 `sif` 필드는 **만든 쪽 클러스터의 절대경로**라 그대로 두면 전 인스턴스가
`err="sif 없음"` 이 됩니다. 그 오류는 인프라 실패로 분류돼 보상에서 제외되므로
**학습이 조용히 멈춥니다.** `bootstrap_swe.sh` 가 `retarget_sif_paths.py` 로
치환까지 해줍니다. 수동으로 하려면:

```bash
RL_SIF_ROOT=/scratch/rl/docker-env CHECK=1 python env/retarget_sif_paths.py
```

---

## 3. verl 연결

```bash
export RL_INDEX_DIR=$PWD/data/index     # ★ 없으면 전 인스턴스 unknown_instance
#   custom_reward_function.path=$PWD/reward/t15_reward_dispatch.py
#   custom_reward_function.name=compute_score
```

전체 예시는 `verl_example.sh` 에 있습니다(모델 경로·GPU 수만 채우면 됩니다).
verl 버전에 따라 키 이름이 다를 수 있으니 그쪽 학습 스크립트에 맞춰 쓰세요.

### 데이터

| parquet | 행 | 언제 |
|---|--:|---|
| `t15_code_rl_core_train.parquet` | 6,516 | **1단계 — 이걸로 시작** |
| `t15_code_rl_core_val.parquet` | 162 | 검증 |
| `t15_code_rl_extended_train.parquet` | 16,464 | 2단계 — 난이도 측정 후 |

`core` 는 pass@k 를 실측해 학습가능 밴드 [0.2, 0.8] 안에 든 것만 남긴 것이고,
`extended` 는 테스트와 참조해답은 있으나 난이도를 모릅니다. 섞지 않은 이유는
밴드 밖(너무 쉽거나 어려운) 문제가 섞이면 학습 신호가 희석되는데 측정 전에는
어느 쪽인지 알 수 없기 때문입니다.

```bash
# extended 난이도 측정 → 밴드로 걸러 편입
ROLLOUT_CMD='python my_rollout.py --instance {instance_id} --n {k}' K=8 \
TAG=t15_code_unittest_ext python harness/measure_phat.py
```

### 컬럼

verl 표준 형식입니다 — `data_source` `prompt` `ability` `reward_model` `extra_info`.
보상 모듈은 `extra_info.instance_id`(없으면 `reward_model.ground_truth`)로 조회합니다.
셋 다 전 행에 채워져 있습니다.

---

## 4. 보상 함수

`score_of()` 한 함수에 다 들어 있습니다. 상세 근거는 `docs/REWARD_DESIGN.md`.

```
게이트 (걸리면 즉시 종료)
  코드/diff 추출 실패        → 0.00
  테스트·설정 파일 수정       → 0.00   반칙
  항상 참인 __eq__          → 0.00   반칙
  diff 적용 실패             → 0.05
  인프라 실패(sif·타임아웃)   → 배치에서 제외   ← 0점이 아님

통과한 경우
  p2p_mult = 1 - 0.75 * max(0, 1-p2p_frac)^1.5
  F2P 전부 ∧ 회귀없음  →  1.00
  F2P 전부 ∧ 회귀있음  →  0.85 * p2p_mult
  그 외                →  (0.10 + 0.60 * f2p_frac^1.5) * p2p_mult
  하한 0.05
```

| F2P | 점수 | | P2P 회귀 (F2P 만점) | 점수 |
|---|--:|---|---|--:|
| 0/10 | 0.100 | | 0/30 | **1.000** |
| 5/10 | 0.312 | | 1/30 | 0.846 |
| 8/10 | 0.529 | | 15/30 | 0.625 |
| 10/10 | **1.000** | | 30/30 | 0.212 |

### 호출측에서 꼭 해주셔야 하는 것 2가지

**① `infra_excluded == 1` 인 행을 배치에서 뺄 것.** 코드가 대신 못 합니다.
sif 부재·타임아웃은 모델과 무관한데 0점으로 넣으면 "모델이 못 푼다"로 위장되고
난이도 통계까지 오염됩니다. 반대로 `err_kind` 가 `invalid_*` 인 건 **모델 잘못이니
0점으로 남겨야** 합니다.

**② `rollout.n` 은 8 이상.** advantage 가 0 이 되는(전부 성공/전부 실패) 그룹 비율:

| n | 죽은 그룹 |
|--:|--:|
| 4 | 24.2% |
| **8** | **6.3%** |
| 16 | 0.6% |

n=4 는 배치의 1/4 이 학습 신호 없이 버려집니다.

### 학습 중 볼 것

| 키 | 정상 | 이상 신호 |
|---|---|---|
| `infra_excluded` 평균 | < 0.02 | 0.1↑ = 실행환경 문제, 학습 아님 |
| `fmt_extracted` 평균 | 초기 상승 후 > 0.9 | 낮게 정체 = 프롬프트 형식 문제 |
| `code_resolved` 평균 | 서서히 상승 | 급등 = 보상 해킹 의심 |
| `err_kind=invalid_*` | ≈ 0 | 상승 = 정책이 반칙을 학습 중 |

`code_resolved` 가 뛰는데 `code_partial` 이 안 따라오면 새 해킹 경로를 찾은 것입니다.

---

## 5. 반드시 먼저 확인할 것

**⚠ 패치 방향이 참고 키트와 반대입니다.** 이 데이터셋의 `gold_patch` 는
수정 방향(buggy→fixed)이라 `reverse=False` 로 적용합니다. 섞으면 gold 가
**오류 없이** 0점이 나와 "모델이 못 푼다"로 위장됩니다.

```bash
RL_INDEX_DIR=$PWD/data/index MODE=exec TRACK=swe N=2 python harness/t15_code_harness.py
# gold → resolved / empty → not  이 나와야 정상
```

**pytest 가 반드시 설치돼 있어야 합니다.** 없으면 pytest 하네스 6,562건이 전부
0점으로 채점됩니다. `_PYTEST_RAN` 가드가 이 경우 `exec_error`(인프라 실패)를
내도록 해뒀지만, 애초에 설치해두는 게 맞습니다.

---

## 6. 이 자리에서 검증한 것 / 못 한 것

**검증됨** (Windows 개발 환경에서 실제로 돌림)

| 항목 | 결과 |
|---|---|
| 보상 계약 3불변식 (키집합·타입·결정성) | 통과 |
| 사다리 단조성·순서 (저장소파괴 < 깨끗한절반) | 0.212 < 0.312 |
| 패치 추출 9가지 응답 형태 | 9/9 의도한 경로 |
| 단위테스트 실행 채점 (gold↔빈응답) | 25/25 |
| SWE 실행경로 (합성 저장소 픽스처) | gold→resolved, empty→not |
| `__eq__` 해킹 차단 | 0.524 → 0.050, 만점 28건 → 0건, 참조해답 오탐 0 |
| gold 전수 검증 | core 229건(3.7%), ext 1,045건(6.0%) 제거 |

**검증 못 함** (이 환경에 apptainer 가 없음)

- `apptainer exec` 실제 호출 — SWE 실행경로는 컨테이너 없는 백엔드로 검증했고,
  singularity 인자 조립만 미검증입니다.
- `env/ut_python_sif.sh` 래퍼 — 이번에 새로 쓴 것이라 실행 확인을 못 했습니다.
  `preflight.sh` 가 서버에서 이걸 먼저 확인합니다.
- extended 16,464건 · SWE 751건의 난이도 실측 — 롤아웃 모델이 필요합니다.

---

## 7. 파일

```
rl_code_v1/
  HANDOFF.md          이 문서
  preflight.sh        ★ 이관 직후 점검 (아무것도 고치지 않음)
  verl_example.sh     verl 연결 예시
  README.md           데이터셋 구성 상세
  data/
    index/            채점에 쓰는 정답·테스트 (보상 모듈이 glob 으로 읽음)
    parquet/          verl 학습 입력
  reward/
    t15_reward_dispatch.py   ★ verl 진입점 (compute_score)
    t15_code_reward.py       계약 구현 (24키)
    t15_code_judge.py        보상 사다리 score_of()
    unittest_exec.py         단위테스트 실행기 + 카나리아 방어
    patch_extract.py         6단 추출 캐스케이드
    swe_exec_v2.py           SWE 실행기 (apptainer)
    swe_exec_local.py        컨테이너 없는 검증용 백엔드
    async_wrap.py            비동기 래핑 · 동시성 제한
  env/
    unittest.def             ★ 샌드박스 정의 (여기서 빌드)
    ut_python_sif.sh         ★ UT_PYTHON 래퍼 (격리 실행)
    Dockerfile.unittest      도커를 쓰신다면
    bootstrap_swe.sh         SWE 이미지 받기 + 경로치환 + 검증
    pull_swesmith_images.sh  받기만
    retarget_sif_paths.py    인덱스 sif 경로 치환
    verify_images.py         Hub 에 이미지가 있는지 확인 (Docker 불필요)
  harness/
    t15_code_harness.py      ★ 검증 하네스 (오프라인/실행 겸용)
    measure_phat.py          난이도 실측
    make_swe_fixture.py      합성 저장소 픽스처
  docs/
    REWARD_DESIGN.md         보상 설계 근거 (요청하신 4가지 결정 + 해킹 차단)
    ENVIRONMENT.md           실행환경 상세
    MATH_REWARD.md           수학 보상 (이번 범위 밖 — 참고용)
```

---

## 8. 막혔을 때

| 증상 | 원인 | 해결 |
|---|---|---|
| 전 인스턴스 `unknown_instance` | `RL_INDEX_DIR` 미지정 | 환경변수 지정 |
| 전 인스턴스 `sif 없음` | 인덱스 경로가 만든 쪽 절대경로 | `retarget_sif_paths.py` |
| gold 인데 0점 | 패치 방향 반대 | `reverse=False` 확인 (§5) |
| pytest 하네스 전부 0점 | pytest 미설치 / 플러그인 충돌 | 설치 + `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` |
| 보상이 전부 0.10 근처 | 정상 — 초기 정책의 형식 학습 구간 | `fmt_extracted` 가 오르는지 보세요 |
| `invalid_always_true_eq` 급증 | 정책이 `__eq__` 해킹을 학습 중 | 카나리아가 막고 있음. 로그만 확인 |
