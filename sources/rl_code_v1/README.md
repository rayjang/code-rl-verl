# `rl_code_v1` — 코딩 특화 RL 데이터셋

`rl_v1`(6,678)을 넓혀 **학습본 23,142 인스턴스**로 만든 자립형 번들입니다.
보상·실행환경·하네스가 모두 들어 있어 이 디렉터리만 옮기면 됩니다.
`rl_v1` 은 그대로 남아 있습니다.

| | |
|---|---|
| 학습 인스턴스 | **23,142** (parquet) |
| 인덱스 전체 | 23,262 (R2E 120 포함 — 학습 제외) |
| 실행 이미지 | SWE 19종(Hub pull) + 단위테스트 1종(직접 빌드) |
| 크기 | 188 MB |
| gold 검증 | **전 인스턴스** 참조해답이 자기 테스트를 통과함 |

---

## 1. 두 서브셋 — 섞지 않았습니다

| subset | 인스턴스 | 난이도 | 바로 학습 가능? |
|---|--:|---|---|
| **core** | 6,678 | p̂ **실측** · 학습가능 밴드 [0.2, 0.8] | ✅ |
| **extended** | 16,464 | p̂ **미측정** | 측정 후 |

`extended` 는 풀에서 p̂ 이 측정되지 않았던 문제들입니다. 테스트와 참조해답은
있어서 **gold 검증은 통과**했지만, 난이도를 모릅니다.

**분리해 담은 이유** — 밴드 밖(너무 쉽거나 너무 어려운) 문제가 섞이면 학습 신호가
희석되는데, 측정 전에는 어느 쪽인지 알 수 없습니다. `core` 만으로 바로 시작하고,
`extended` 는 측정 후 밴드로 걸러 편입하는 것이 안전합니다.

```bash
# extended 난이도 측정 → 밴드 밖은 빼고 편입
ROLLOUT_CMD='python my_rollout.py --instance {instance_id} --n {k}' K=8 \
TAG=t15_code_unittest_ext python harness/measure_phat.py
```

### core 구성

| 트랙 | 인스턴스 | 실행 | p̂ 출처 |
|---|--:|---|---|
| `t15_repo_patch` (SWE-smith) | 751 | 저장소 이미지 19종 · F2P/P2P pytest | judge 라벨 매핑(추정) |
| `t15_unittest_impl` | 5,927 | 범용 파이썬 샌드박스 | **pass@k 실측** |
| `t15_code_r2e` (부록) | 120 | — | 기본 제외(§5) |

### extended 구성

| harness | 인스턴스 | upstream |
|---|--:|---|
| `function` | 9,902 | opencodeinstruct 9,082 · ko-native 820 |
| `pytest` | 6,562 | kodcode |

언어는 en 15,644 / ko 820 입니다.

gold 검증 **17,509 → 16,464 (94.0%)**. 1,045건(6.0%)은 참조해답이 자기 테스트를
통과하지 못해 제외했습니다 — 보상 상한이 도달 불가능한 인스턴스입니다.

---

## 2. 파일

```
rl_code_v1/
  data/
    index/
      t15_code_swesmith.{learnable,full}.jsonl          751   core
      t15_code_unittest.{learnable,full}.jsonl        5,927   core
      t15_code_unittest_ext.{learnable,full}.jsonl   16,464   extended
      t15_code_r2e.{learnable,full}.jsonl               120   부록
      images_t15_code_swesmith.txt · images_manifest.json
    parquet/
      t15_code_rl_core_train.parquet      6,516
      t15_code_rl_core_val.parquet          162
      t15_code_rl_extended_train.parquet 16,464
  reward/    보상·판정기·실행기 (rl_v1 과 동일)
  env/       .def · Dockerfile · pull/bootstrap 스크립트
  harness/   검증 하네스 · 난이도 측정 · 합성 픽스처
  docs/      REWARD_DESIGN.md · MATH_REWARD.md · ENVIRONMENT.md
```

보상 설계(요청하신 4가지 결정)와 실행환경 준비는 `docs/` 를 그대로 보시면 됩니다.

---

## 3. 시작

```bash
# ① 오프라인 계약·사다리 검사
python harness/t15_code_harness.py

# ② 단위테스트 이미지 → core + extended 실행 검증
cd env && apptainer build t15_unittest.sif unittest.def && cd -
RL_INDEX_DIR=data/index MODE=exec TRACK=unittest N=30 python harness/t15_code_harness.py

# ③ SWE 이미지 19종 → 실행 검증까지 한 번에
DEST=/scratch/rl/docker-env bash env/bootstrap_swe.sh

# ④ verl 연결
export RL_INDEX_DIR=$PWD/data/index
#   custom_reward_function.path=$PWD/reward/t15_reward_dispatch.py
#   custom_reward_function.name=compute_score
```

`RL_INDEX_DIR` 을 반드시 지정하세요. 보상 모듈이 `t15_code_unittest*.full.jsonl`
을 glob 으로 읽어 core 와 extended 를 함께 적재합니다.

---

## 4. `rl_v1` 대비 바뀐 것

1. **extended 16,464건 추가** — 풀에서 미측정이던 문제 중 gold 검증 통과분.
2. **인덱스 중복 제거** — 같은 `instance_id` 가 **다른 테스트 집합**으로 두 번
   들어 있는 경우가 있었습니다(core 2건, ext 10건). 보상은 id 로 조회하므로
   하나가 다른 하나를 덮고, 덮인 행은 **자기 것이 아닌 테스트로 채점**됩니다.
   테스트가 많은 쪽(변별력이 높은 쪽)을 남기도록 고쳤습니다.
3. **보상 모듈이 인덱스를 glob 으로 읽습니다** — 파일 이름을 고정해 뒀더니
   확장분이 통째로 `unknown_instance` 가 됐습니다. 그건 인프라 실패로 분류돼
   보상에서 빠지므로, **데이터가 늘었는데 학습에는 안 들어오는 것**을 눈치채기
   어렵습니다. 못 찾으면 예외를 내도록 바꿨습니다.

2·3은 `rl_v1` 에도 반영했습니다.

---

## 5. 알아둘 점

- **⚠ 패치 방향이 참고 키트와 반대입니다.** 이 데이터셋의 `gold_patch` 는 수정
  방향(buggy→fixed)이라 `reverse=False` 로 적용합니다. 섞으면 gold 가 오류 없이
  0점이 되고 "모델이 못 푼다"로 위장됩니다. 이미지 받으신 직후
  `MODE=exec TRACK=swe` 로 먼저 확인하세요.
- **SWE 751건의 난이도는 추정치**입니다(`p_hat_source="judge_label_mapped"`).
  `harness/measure_phat.py` 로 실측값으로 갈아끼우세요.
- **extended 는 난이도가 없습니다** (`p_hat: null`, `difficulty_band: "unmeasured"`).
  0 으로 채우지 않은 이유는 "가장 어려움"으로 오독되기 때문입니다.
- **R2E 120건은 학습본에서 뺐습니다.** 실행 하네스가 `test_patch` 를 요구하는데
  이 데이터에 없습니다. 인덱스만 넣어뒀습니다.
- **벤치마크 오염 없음** — SWE-smith 합성 인스턴스와 코딩 문제 풀이라
  SWE-bench/HumanEval 원본이 섞여 있지 않습니다. (SFT 쪽 `sft_code_v1` 에는
  1,472행 있으니 그쪽은 `eval_contamination` 로 거르세요.)

---

## 6. 재현

```bash
python build/rl_build_unittest_ext.py     # 확장 후보 인덱스
python build/rl_validate_gold_ext.py      # gold 전수 검증 (12워커 38분)
python build/build_rl_code.py             # core + extended 병합 -> rl_code_v1/
```
