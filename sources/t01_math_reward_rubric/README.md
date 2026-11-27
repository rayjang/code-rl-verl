---
license: other
task_categories: [text-generation]
language: [ko, en]
tags: [math, reinforcement-learning, verl, ruscarl, reward]
---

# T01 수학 RL — 인계본

RuscaRL 학습에 필요한 것 전부. **파일 세 종류**다.

| 파일 | 역할 | 언제 쓰이나 |
|---|---|---|
| `t01_math_reward.py` | 정오답 채점 (보상) | 롤아웃 **뒤**, 매 스텝 |
| `rubrics/rubric_math.jsonl` | 비계 문구 (프롬프트) | 롤아웃 **전**, 학습 초반 22%만 |
| `rl_5k_ko.jsonl` / `_en` | 학습 데이터 4,911문제 | — |

⚠ **채점기는 루브릭을 읽지 않는다.** 비계는 프롬프트에만 들어가고 보상은 처음부터
끝까지 rule 기반이다. 루브릭을 바꿔도 채점기는 손댈 필요가 없다.

```python
from huggingface_hub import hf_hub_download
R = "evergyu/t01-math-rl-5k"
for f in ("t01_math_reward.py", "rubrics/rubric_math.jsonl", "rl_5k_ko.jsonl"):
    hf_hub_download(R, f, repo_type="dataset", local_dir=".")
```

## 데이터 — `rl_5k_ko.jsonl` / `rl_5k_en.jsonl`

각 4,911행. uid·행 순서가 서로 같다(`ko[i].uid == en[i].uid`).

```
uid        문항 식별자 — 루브릭 join 키
question_ko / question    문제
gt         정답  ← ground_truth 로 넘길 값
answer     정답 풀이 전문   ⚠ 이걸 넘기면 전 행이 오답이 된다
reasoning  사고 과정
scores.difficulty_band    learnable / too_easy / too_hard
```

**5K는 "어려운 것"이 아니라 "학습 가능 구간만 남긴 것"이다.**
`difficulty_band`가 learnable 96.8%, too_hard는 1.7%뿐이다(20K는 too_easy가 63.5%).
GRPO에서 전원 정답·전원 오답은 advantage가 0이라 신호가 없으므로, 양끝을 자른 쪽이 낫다.

정제 이력: v4 19,030 → v5 −122 → v6 18,634 (20K 기준, 총 396행 제거).
5K는 그 안의 learnable 부분집합이다.

## 채점기 — `t01_math_reward.py`

```
custom_reward_function.path=.../t01_math_reward.py
custom_reward_function.name=compute_score_dict
```

파일 하나, 외부 의존 없음. 반환 키 21개, 전 행 동일 집합, float·int만, 결정적.
`answer_match` 는 **순수 정오답**이다 — 형식 점수를 섞지 않았다(길이 제어가 이 값으로
정답 군집을 만들기 때문).

추출 3단(`\boxed{}` → `Answer:` 줄 → 마지막 수식) 뒤 동치 tier 11개를 순서대로 시도한다.
기호 비교는 `math_verify`(없으면 sympy)를 쓰되 **시계 기반 타임아웃을 쓰지 않는다** —
같은 입력이 부하에 따라 다르게 채점되면 학습 워커와 검증 노드가 어긋난다.

```
자체시험     정규화 61 · 추출 24 · 동치 93
공식 하네스   direct · dispatch 통과 (정답400/오답200 완전분리, 결정성 OK)
soak         50만+ 호출 계약위반 0 / 멈춤 0 / 비결정 0
롤아웃 검증   10라운드 x 3모델 = 4,350응답, LLM판정기 + 에이전트 독립 2표
```

## 루브릭 — `rubrics/rubric_math.jsonl`

T15 `t15_multitask_build.py` 의 `load_rubrics()` 규격 그대로다(그 함수로 읽는 것을 확인했다).
7개 카테고리 × ko/en, 문항당 3기준, 4,911행 전수.

```jsonl
{"index": "kd::1e8f38…", "criteria": [
  {"criterion": "치환·부분적분·극좌표… 중 하나를 고르고 무엇을 무엇으로 바꾸는지 …",
   "points": 3.0,
   "tags": {"judge": null, "inject": true, "scaffold_rank": 1,
            "scaffold_kind": "calculus", "verify": "strategy", "reward": false}}
]}
```

### ⚠ 딱 하나만 맞춰주면 된다 — `index = uid`

T15 빌더는 `extra_info.index` 로 루브릭을 붙이고, **없으면 즉시 예외**를 낸다.
조용히 넘어가지 않으니 틀리면 바로 안다.

    ei["index"] = row["uid"]

이 루브릭이 5K uid 4,911개를 **100% 덮는다**(고아 index 0개).

### 빌더 연결

```python
RUB = {"math": ".../rubrics/rubric_math.jsonl"}
rub = load_rubrics(RUB["math"])          # index → criteria
ei["rubrics"] = rub.get(row["uid"])      # list[RUBRIC_TYPE], JSON 문자열 아님
ei["rubric_profile"] = "math"
```

### 학습 기동

```bash
export PYTHONPATH=/path/to/rusca:$PYTHONPATH
python3 -m verl.trainer.main_ppo \
  actor_rollout_ref.rollout.agent.default_agent_loop=rusca_scaffold_agent \
  actor_rollout_ref.rollout.agent.agent_loop_config_path=.../rusca_agent_loop.yaml \
  +actor_rollout_ref.rollout.custom.rusca.enable=True \
  +actor_rollout_ref.rollout.custom.rusca.profile=math \
  +actor_rollout_ref.rollout.custom.rusca.total_steps=$STEPS \
  actor_rollout_ref.rollout.calculate_log_probs=False \
  custom_reward_function.path=.../t01_math_reward.py \
  custom_reward_function.name=compute_score_dict
```

⚠ `calculate_log_probs=True` 와 병용 금지 — rollout log-prob은 비계 조건 값이라
old로 쓰면 importance ratio가 어긋난다.
⚠ `static_pack` 은 지정하지 않는다. 전수에 루브릭이 있어 폴백이 필요 없고,
지정하면 데이터 누락이 조용히 덮인다.

## 루브릭 효과 — 있는 그대로

이 루브릭(7카테고리 일반 지침)은 **측정에서 기저율과 구분되지 않았다.**

```
기저(무비계 재추첨)   탐색 개방 10.7%
카테고리 루브릭        10.9%   z=+0.06
문제별 힌트            16.4% (4B) · 32.3% (14B, 정답률 27.3%→37.4%)
```

`p0==0` 은 "확률 0"이 아니라 "8번 중 0번"이라, 아무것도 안 해도 10.7%가 열린다.
그 기저율을 넘지 못했다. 세 판(절차지시 / 조건부 / 도구메뉴) 모두 같은 결과였다.

실제로 통한 것은 **문제별 힌트**다. 다만 3,674종이라 사람이 유지할 수 없고
새 데이터마다 재생성해야 한다. 바꾸려면 같은 `index`/`criteria` 규격으로 변환만 하면 된다.

## 알려진 한계 (채점기)

1. **산문에 박힌 답** — `\boxed{f is identically 0 on D}` 처럼 답이 문장 가운데 있으면
   못 잡는다. 잡으려면 산문 파싱이 필요하고, 그러면 과대평가가 되살아난다.
2. **복소 분리 표기** — `\frac{6+17i}{25}` vs `\frac{6}{25}+\frac{17}{25}i` (math_verify 한계).
3. **더미 변수 이름** — `x^k-1` vs `t^k-1`. 무시하면 `f(x)=x` 와 `f(x)=t` 도 같아진다.
4. **아주 큰 대수식** — 모양 가드에 걸려 기호 비교를 건너뛴다.
5. **잘린 응답** — `\boxed` 없이 잘리면 중간 줄을 답으로 뽑을 수 있다(`math_truncated` 로 관측).

원본 88K·SFT·정제 리포트는 `evergyu/math-publicai-translate` 에 있다.
