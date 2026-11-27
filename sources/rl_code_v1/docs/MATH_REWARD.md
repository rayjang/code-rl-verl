# 수학 채점기 — 이메일 (1)

`reward/math/t01_math_reward.py` 가 `T01_SCORER` 슬롯에 꽂는 구현입니다.
키트의 `t01_math_harness.py` 로 **계약 검증을 통과**했습니다.

```
경로: 직접 rl_v1/reward/math/t01_math_reward.py
데이터: build/math_fixture.jsonl  31행
  [OK ] gold(answer) 존재            결측 0행
  [OK ] 예외·None·NaN·비허용타입 없음   위반 0건
  [OK ] 전 행 키 집합 동일             1종
  [OK ] 필수 키 'score' / 'answer_match' / 'score_before_overlong'
  [OK ] answer_match ∈ {0,1}
  [OK ] 정답 점수 > 오답 점수 (분리)     정답 min=1.000 / 오답 max=0.000
  [OK ] 동일 입력 → 동일 출력(결정성)
판정: 통과 — 본학습 연결 가능
```

---

## 1. 채점기의 전부는 두 함수입니다

키트 스텁이 TODO 로 남긴 자리가 정확히 여기입니다.

| | 스텁 기본값 | 여기 구현 |
|---|---|---|
| `extract_answer` | 정규식 `\boxed{}` 1단 중첩 | **중괄호 균형 파싱** + `Answer:`/`정답:` + GSM8K `####` |
| `is_equivalent` | 공백제거 문자열 일치 | **5단계 동치 판정** |

스텁 그대로 두면 `\frac{1}{2}` 와 `0.5`, `{1,2}` 와 `{2,1}` 이 전부 오답입니다.
수학에서 이건 **채점기 버그가 "모델이 못 푼다"로 위장되는** 대표 경로입니다
(T01 문서 §7-4가 경고하는 그것).

### `extract_answer` — 중괄호를 세어야 하는 이유

정규식은 중첩을 못 셉니다. 스텁의 패턴은 1단 중첩까지만 허용해서
`\boxed{\frac{\sqrt{2}}{2}}` 같은 2단 중첩에서 **잘린 답**을 돌려줍니다.
잘린 답은 빈 답이 아니라 *틀린 답*이라 더 나쁩니다 — `math_pred_empty` 지표에도
안 잡힙니다.

여기서는 `\boxed{` 를 만나면 깊이를 세어 짝이 맞는 `}` 까지 잘라냅니다.
여러 개면 **마지막 것**을 씁니다(모델은 중간 계산도 boxed 로 쓰는 습관이 있습니다).

### `is_equivalent` — 5단계

| 단계 | 판정 | 예 |
|--:|---|---|
| 1 | 정규화 문자열 일치 | `42개` = `42`, `1,234` = `1234`, `\dfrac` = `\frac` |
| 2 | 수치 비교 (상대오차 1e-6) | `\frac{1}{2}` = `0.5` = `1/2` |
| 3 | 집합/순서쌍 | `\{1,2,3\}` = `\{3,2,1\}`, `(1,2)` ≠ `(2,1)` |
| 4 | sympy 기호 동치 | `x+1` = `1+x` |
| 5 | 불일치 | |

**정규화가 하지 않는 것** — 값을 바꾸는 변환은 안 합니다. 단위 꼬리(`개`, `cm`),
`\text{}`, `$`, `\left/\right`, 천단위 쉼표, 퍼센트 기호처럼 **표기만** 걷어냅니다.

---

## 2. sympy 는 선택입니다 (그리고 그게 드러납니다)

`sympy` 와 `parse_latex` 를 **따로** import 합니다. 한 블록으로 묶으면
`parse_latex` 가 요구하는 `antlr4-python3-runtime` 만 없어도 **sympify 경로까지
통째로 꺼져** `x+1` vs `1+x` 가 조용히 오답이 됩니다. 실제로 처음에 그렇게
만들었다가 픽스처에서 잡혔습니다.

두 상태가 반환 키로 나갑니다:

| 키 | 뜻 |
|---|---|
| `math_sympy_available` | sympy 로드 여부 |
| `math_latex_parser_available` | `parse_latex`(antlr4) 사용 가능 여부 |
| `math_equiv_path` | 어느 단계에서 판정했는지 (`string`/`numeric`/`collection`/`sympy`/`no_match`/`empty`) |

학습 중 `math_equiv_path` 분포를 보면 채점기가 어디서 막히는지 바로 보입니다.
`no_match` 가 급증하면 모델이 아니라 파서를 먼저 의심하세요.

권장(선택): `pip install antlr4-python3-runtime==4.11` 이면 LaTeX 파싱 경로까지
켜집니다. 없어도 sympify 경로로 대부분 잡힙니다.

**병리적 입력 방어** — sympy 는 긴 식에서 오래 걸립니다. 타임아웃 대신
`T01_SYMPY_MAX_LEN`(기본 200자) 길이 상한으로 막습니다. 타임아웃은 결정성을
깨뜨려 계약 불변식 3을 위반합니다.

---

## 3. 검증 픽스처

키트 하네스는 응답을 `\boxed{gold}` 로 만들어 넣으므로 **표기가 완전히 같은
경우만** 검사합니다. 실제 롤아웃은 `1/2` 를 `\frac{1}{2}` 로 씁니다.
그래서 표기 차이를 노린 31건 픽스처를 따로 만들었습니다 (`build/math_fixture.py`).

| | 건수 | 결과 |
|---|--:|---|
| 같아야 하는 것 (표기만 다름) | 22 | 22/22 |
| 달라야 하는 것 (실제로 다른 값) | 9 | 9/9 |

같아야 하는 것: 정수/소수, 단위 꼬리, 천단위 쉼표, dfrac, 분수↔소수,
2단 중첩 boxed, 퍼센트 기호, 교환법칙, 집합 순서, `Answer:`/`정답:`/`####`,
`\text{}`, `$…$`, 마지막 boxed 채택.

달라야 하는 것: 다른 값, 자릿수 차이, 답 없음, 빈 응답, 원소 수 차이,
순서쌍 순서, 다른 식, 부호.

```bash
python build/math_fixture.py
T01_SCORER=rl_v1/reward/math/t01_math_reward.py \
T01_DATA=build/math_fixture.jsonl \
RESP_FILE=build/math_fixture_resp.jsonl \
GOLD_KEY=answer N=100 python 참고자료/ex/t01_math_kit/t01_math_harness.py
```

---

## 4. RUSCA — rubric → rule-only 전환

이메일에 쓰신 그대로, 비계는 초반에만 주입되고 자동으로 걷혀 rule-only 로
넘어갑니다. **보상 함수는 처음부터 끝까지 rule 기반**이고, 비계는 rollout 생성에만
관여합니다(advantage 에는 개입하지 않음).

수학은 키트의 `MATH` 프로파일을 그대로 씁니다 (`rubric_profile="math"`).
탈락 순위: `answer_hint`/`step_hint`(0) → `strategy`/`subgoal`(1) →
`key_condition`(2) → `show_work`/`self_check`(3) → `answer_format`/`no_skip`(4).

코드 트랙에도 같은 구조를 적용했고, 실제로 검증했습니다 — §REWARD_DESIGN.md 및
`build/rl_validate_rubrics.py`:

```
검사 6,518행  프로파일=code       스키마 위반: 0건
   step  lam(i=0)   주입 기준수(variant별)
      0    1.0000   6 6 6 5 6 5
     10    0.5000   3 3 3 3 3 3
     12    0.0067   0 0 0 0 0 0     ← 24% 지점에서 비계 완전 제거
     50    0.0000   0 0 0 0 0 0
  학습 종료 시 주입 0 (rule-only 전환): True
```

---

## 5. 수학 **데이터**는 못 만들었습니다

채점기는 만들었지만 수학 RL 데이터는 만들지 못했습니다.

가진 코퍼스(`sft_v1` 791,906행)에서 수학은 **1,188행뿐이고, 고유 문제는 66개**
입니다(나머지는 번역·패러프레이즈 증강). 게다가 `\boxed{}` 형식 답이 **0건**이라
채점 가능한 gold 가 없습니다. 이 상태로 RL 데이터를 만들면 보상이 검증 불가능한
데이터가 됩니다.

T01 문서 §6이 가리키는 `synth/T01/rl_questions_ko.jsonl`(100,000행)에도
gold 가 없다고 되어 있으니, **gold 를 포함한 수학 데이터가 도착하면** 그 파일을
`T01_DATA` 로 지정해 하네스를 다시 돌리시면 됩니다. 그때 확인할 값 3가지:

| 자리표시자 | 확인 방법 |
|---|---|
| `GOLD_KEY` | 기본 `answer`. 다르면 지정 (`reward_model.ground_truth` 도 자동 탐색) |
| `QKEY` | 기본 `question_ko` |
| `math_equiv_path` 분포 | `no_match` 가 많으면 정규화 규칙을 그 데이터에 맞춰 보강 |
