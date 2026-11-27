# RL algorithm configuration — evidence dossier (local sources vs. public definitions)

Target configuration under study: **GRPO advantage + GSPO loss + token-mean + std on + DDCA + RUSCA + hierarchical sampler + multi-task reward**.

Local material available (read-only): `/scratch/r919a03/code_verl_test/sources/rl_code_v1` and `/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric`. The bundles `t15_rl_bundle.tar.gz`, `t01_math_kit.tar.gz`, `swe_code_kit.tar.gz` are absent (verified: `find sources -maxdepth 4` lists only the two directories above).

Scratch outputs written (allowed dir): `/scratch/r919a03/code_verl_test/data/processed/analysis/step1_grep.txt` (full raw grep with `-C3`, 1,635 lines), `.../analysis/verl_src/verl-0.9.0/` (upstream verl v0.9.0 tarball used for line-exact citations), `.../analysis/ruscarl_v7.txt`, `ddca_v1.txt`, `gspo.txt` (arXiv HTML converted to text).

---

## 1. Step 1 — grep results (case-insensitive, `sources/`, excluding `*.parquet`, `*.full.jsonl`, `*.learnable.jsonl`, `rubric_math.jsonl`, `sample.jsonl`, `images_manifest.json`, `images_t15_code_*.txt`)

Hit counts: rusca 10 · ddca 5 · **gspo 0** · grpo 4 · **token.mean 0** · **token_mean 0** · **norm_adv 0** · std 27 · **hierarch 0** · variant 1 · **sampler 0** · **multi.task 0** · multitask 1 · t15_reward_multi 4 · T01_SCORER 5 · T15 159 · agent_loop 4 · scaffold 3 · lam( 1 · overlong 59 · answer_match 19 · static_pack 1 · load_rubrics 2 · rubric_profile 2 · calculate_log_probs 2 · kit 1.

**Zero-hit patterns (nothing anywhere in local sources): `gspo`, `token.mean`/`token_mean`, `norm_adv`, `hierarch`, `sampler`, `multi.task`.** Consequently GSPO, token-mean, std-normalisation and the hierarchical sampler have **no local evidence at all**; everything about them below comes from public sources.

### 1.1 `rusca` (10 hits)
- `t01_math_reward_rubric/README.md:5` — front-matter `tags: [math, reinforcement-learning, verl, ruscarl, reward]` (ctx :2-8).
- `t01_math_reward_rubric/README.md:10` — "RuscaRL 학습에 필요한 것 전부. **파일 세 종류**다." followed by the table :12-16: `t01_math_reward.py` = correctness scorer (reward), used *after* rollout every step; `rubrics/rubric_math.jsonl` = scaffold text (prompt), used *before* rollout, "학습 초반 22%만" (only first 22 % of training); `rl_5k_ko.jsonl/_en` = 4,911 training problems.
- `t01_math_reward_rubric/README.md:105-111` — launch command:
  ```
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
  (ctx :102-115).
- `t01_math_reward_rubric/t01_math_reward.py:11-12` — "rubric(RuscaRL 비계)은 프롬프트에만 들어가고 이 채점기는 관여하지 않는다 — 보상은 처음부터 끝까지 rule 기반이다." (ctx :8-13).
- `rl_code_v1/docs/MATH_REWARD.md:114-118` — "## 4. RUSCA — rubric → rule-only 전환 … 비계는 초반에만 주입되고 자동으로 걷혀 rule-only 로 넘어갑니다. **보상 함수는 처음부터 끝까지 rule 기반**이고, 비계는 rollout 생성에만 관여합니다(advantage 에는 개입하지 않음)."

### 1.2 `ddca` (5 hits)
- `t01_math_reward_rubric/t01_math_reward.py:4-8` — "score = answer_match × overlong_penalty (형식 점수를 섞지 않는다) · **answer_match 는 순수 정오답이다.** … DDCA가 이 값으로 정답 군집을 만들기 때문에, 형식이 섞이면 같은 답을 쓴 롤아웃이 다른 군집으로 갈라진다."
- `t01_math_reward_rubric/t01_math_reward.py:1150-1153` — `# 계약 3종. ⚠ answer_match는 **순수 정오만** — DDCA가 이 값으로 정답 클러스터를 나눈다(ray_trainer.py:315). 감점이 섞이면 길이 신호가 오염된다.` then `"score": float(base + ov["overlong_penalty"]), "answer_match": float(base),` (ctx :1147-1154).
- `rl_code_v1/docs/REWARD_DESIGN.md:224-225` — "`answer_match` 에 부분점수를 넣지 않은 것이 중요합니다. DDCA 는 이 값으로 정답 클러스터를 가르는데, 부분점수가 섞이면 길이 신호가 오염됩니다." (ctx :221-227).
- `rl_code_v1/reward/t15_code_reward.py:14-18` — "DDCA 가 쓰는 3키: score (final reward after overlong penalty) / answer_match 0/1 — **부분점수가 아니라 resolved 여부** / score_before_overlong".
- `rl_code_v1/reward/t15_code_reward.py:151-152` — `# DDCA 정답 클러스터는 resolved 로만 가른다 — 부분점수를 섞으면 길이 신호가 오염된다` / `out["answer_match"] = 1.0 if r.get("resolved") else 0.0` (ctx :148-153).

### 1.3 `grpo` (4 hits)
- `t01_math_reward_rubric/README.md:43` — "GRPO에서 전원 정답·전원 오답은 advantage가 0이라 신호가 없으므로, 양끝을 자른 쪽이 낫다." (data filtered to `difficulty_band=learnable` 96.8 %, ctx :40-46).
- `rl_code_v1/verl_example.sh:33` — `algorithm.adv_estimator=grpo \` (ctx :30-36).
- `rl_code_v1/docs/REWARD_DESIGN.md:75` — all-or-nothing reward makes "GRPO 의 그룹 내 분산이 사라집니다" (ctx :72-78).
- `rl_code_v1/docs/REWARD_DESIGN.md:83-84` — gap between partial cap 0.70 and resolved 1.00 "GRPO 의 그룹 상대 advantage 에서 이 간격이 그대로 gradient 로 갑니다" (ctx :80-86).

### 1.4 `variant` / `lam(` (1 hit each, same block)
- `rl_code_v1/docs/MATH_REWARD.md:127-135`:
  ```
  검사 6,518행  프로파일=code       스키마 위반: 0건
     step  lam(i=0)   주입 기준수(variant별)
        0    1.0000   6 6 6 5 6 5
       10    0.5000   3 3 3 3 3 3
       12    0.0067   0 0 0 0 0 0     ← 24% 지점에서 비계 완전 제거
       50    0.0000   0 0 0 0 0 0
    학습 종료 시 주입 0 (rule-only 전환): True
  ```
  (produced by the missing `build/rl_validate_rubrics.py`, :125).

### 1.5 `multitask` / `load_rubrics` / `rubric_profile` / `static_pack` / `scaffold`
- `t01_math_reward_rubric/README.md:72-73` — "T15 `t15_multitask_build.py` 의 `load_rubrics()` 규격 그대로다(그 함수로 읽는 것을 확인했다). 7개 카테고리 × ko/en, 문항당 3기준, 4,911행 전수."
- `t01_math_reward_rubric/README.md:76-81` — rubric row schema: `{"index": "kd::…", "criteria": [{"criterion": "...", "points": 3.0, "tags": {"judge": null, "inject": true, "scaffold_rank": 1, "scaffold_kind": "calculus", "verify": "strategy", "reward": false}}]}`.
- `t01_math_reward_rubric/README.md:84-91` — "index = uid"; the T15 builder attaches rubrics via `extra_info.index` and raises immediately if missing; rubrics cover 100 % of the 4,911 uids.
- `t01_math_reward_rubric/README.md:95-100` — builder hookup: `rub = load_rubrics(RUB["math"])  # index → criteria`; `ei["rubrics"] = rub.get(row["uid"])  # list[RUBRIC_TYPE], JSON 문자열 아님`; `ei["rubric_profile"] = "math"`.
- `t01_math_reward_rubric/README.md:119-120` — "⚠ `static_pack` 은 지정하지 않는다. 전수에 루브릭이 있어 폴백이 필요 없고, 지정하면 데이터 누락이 조용히 덮인다."
- `rl_code_v1/docs/MATH_REWARD.md:120-122` — "수학은 키트의 `MATH` 프로파일을 그대로 씁니다 (`rubric_profile="math"`). 탈락 순위: `answer_hint`/`step_hint`(0) → `strategy`/`subgoal`(1) → `key_condition`(2) → `show_work`/`self_check`(3) → `answer_format`/`no_skip`(4)."
- `t01_math_reward_rubric/README.md:107` — `default_agent_loop=rusca_scaffold_agent` (see 1.1).

### 1.6 `t15_reward_multi` / `T01_SCORER` / `kit`
- `rl_code_v1/reward/t15_reward_dispatch.py:2-6` — "다중 task dispatcher — 기존 `t15_reward_multi.py` 를 **포크하지 않고 감싼다**. t15_repo_patch / t15_unittest_impl → 코드 실행채점 (t15_code_reward); t01_* → T01_SCORER (수학); t03_* / 그 외 t15_* → 기존 dispatcher 그대로".
- `rl_code_v1/reward/t15_reward_dispatch.py:34` — `T15_DIR = os.environ.get("T15_DIR", "/scratch/r919a13/data/T15_longctx")`; `:48-55` loads `os.path.join(T15_DIR, "t15_reward_multi.py")` if present, else records `_base_err = "없음: …"`.
- `rl_code_v1/reward/t15_reward_dispatch.py:71-74` — base template probe calls `_BASE.compute_score_dict("t15_longctx_qa", "Answer: none", "__tpl__", {"gold_keys": [...], "question": "q", "evidence": [], "valid_response_length": 1, "max_response_length": MAXRESP})`.
- `rl_code_v1/docs/REWARD_DESIGN.md:238-244` — "dispatcher 연결은 `t15_reward_multi.py` 에 아래를 추가하면 됩니다 (수학의 `T01_SCORER` 슬롯과 같은 방식): `if ds.startswith(("t15_repo_patch", "t15_unittest")): d = _CODE.compute_score_dict(...)`".
- `rl_code_v1/docs/MATH_REWARD.md:3-4` — "`reward/math/t01_math_reward.py` 가 `T01_SCORER` 슬롯에 꽂는 구현입니다. 키트의 `t01_math_harness.py` 로 **계약 검증을 통과**했습니다."
- `rl_code_v1/docs/MATH_REWARD.md:106-109` — `T01_SCORER=rl_v1/reward/math/t01_math_reward.py T01_DATA=build/math_fixture.jsonl RESP_FILE=build/math_fixture_resp.jsonl GOLD_KEY=answer N=100 python 참고자료/ex/t01_math_kit/t01_math_harness.py` (the only `kit` hit).
- `rl_code_v1/reward/math/t01_math_reward.py:2` — "T01 수학 채점기 — `T01_SCORER` 슬롯에 꽂는 구현."

### 1.7 `agent_loop` / `calculate_log_probs`
- `t01_math_reward_rubric/t01_math_reward.py:1081-1082` — "gold 형태 코드 — ⚠ 문자열이 아니라 int. verl이 첫 행 키로 지표 배열을 만들고 np.mean을 돌린다(agent_loop.py:1080)."
- `rl_code_v1/reward/t15_reward_dispatch.py:15-21` — "verl 은 배치 **첫 행의 키**로 지표 배열을 만듭니다 (`experimental/agent_loop/agent_loop.py:1080`). 코드 행이 24키, 장문 행이 38키를 내면 배치가 섞이는 순간 `np.mean(None)` 으로 죽습니다(2026-08-23 val 크래시와 같은 유형)."
- `t01_math_reward_rubric/README.md:112` — `actor_rollout_ref.rollout.calculate_log_probs=False`; `:117-118` — "⚠ `calculate_log_probs=True` 와 병용 금지 — rollout log-prob은 비계 조건 값이라 old로 쓰면 importance ratio가 어긋난다."

### 1.8 `std` (27 hits) — **all non-algorithmic**
Every hit is `stdout`/`stderr`/`stdio`: `t01_math_reward_rubric/t01_math_reward.py:1132` (`sys.stderr.write`), `rl_code_v1/env/verify_images.py:17`, `rl_code_v1/harness/measure_phat.py:12,24,43`, `rl_code_v1/harness/make_swe_fixture.py:76,86,155`, `rl_code_v1/harness/t15_code_harness.py:21`, `rl_code_v1/docs/ENVIRONMENT.md:205`, `rl_code_v1/docs/REWARD_DESIGN.md:204` (`stdio` harness), `rl_code_v1/reward/swe_exec_v2.py:108,129`, `rl_code_v1/reward/unittest_exec.py:10,81,84,86,89,147,152,158,292`, `rl_code_v1/reward/async_wrap.py:93`, `rl_code_v1/reward/swe_exec_local.py:72,81,101,114`. No mention of advantage std-normalisation anywhere.

### 1.9 `overlong` (59 hits) — the length-shaping used by every scorer
- Env knobs: `rl_code_v1/verl_example.sh:18-20` (`# 선택 — 응답 길이 감점을 켤 때만 / # export T15_OVERLONG_BUFFER=1024 / # export T15_OVERLONG_PENALTY=1.0`), `:40` `data.filter_overlong_prompts=True`.
- `t01_math_reward_rubric/t01_math_reward.py:1077-1079` — `OVERLONG_BUFFER = int(os.environ.get("T15_OVERLONG_BUFFER", "0"))`, `OVERLONG_PENALTY = float(… "T15_OVERLONG_PENALTY", "1.0")`, `MAXRESP = int(… "T15_MAXRESP", "15360")`; `:1075-1076` "⚠ 새 T01_* env는 Ray 액터에 안 닿아 조용히 꺼지므로 만들지 않는다 (constants_ppo.py:81~103 전파 목록)".
- Formula `t01_math_reward_rubric/t01_math_reward.py:1102-1122` (docstring :1103 "t15_reward_v3.py:543~601 및 dispatcher `_overlong_fields`와 **동일 산식**"):
  `exceed = rl - (ml - OVERLONG_BUFFER); if exceed > 0: frac = min(1, exceed/OVERLONG_BUFFER); pen = -frac * OVERLONG_PENALTY`; returns `score_before_overlong, overlong_penalty, overlong_fraction, overlong_active, at_response_limit, resp_tokens, resp_limit`; raises if buffer>0 and `valid_response_length`/`max_response_length` missing (:1107-1109). Same formula in `rl_code_v1/reward/t15_code_reward.py:86-102` and `rl_code_v1/reward/math/t01_math_reward.py:241-253`.
- Contract keys `score / answer_match / score_before_overlong` required: `rl_code_v1/harness/t15_code_harness.py:96`, `rl_code_v1/docs/MATH_REWARD.md:12`, `rl_code_v1/docs/REWARD_DESIGN.md:220-222`, `rl_code_v1/reward/t15_code_reward.py:41`, `rl_code_v1/reward/math/t01_math_reward.py:224-225`.

### 1.10 `answer_match` (19 hits)
`t01_math_reward_rubric/README.md:56`; `t01_math_reward_rubric/t01_math_reward.py:4,6,33,1150,1153`; `rl_code_v1/harness/t15_code_harness.py:10,96,101` (`check("answer_match ∈ {0,1}", …)`; `:102` `check("score ∈ [-1,1]", …)`); `rl_code_v1/docs/REWARD_DESIGN.md:221,224`; `rl_code_v1/docs/MATH_REWARD.md:12,13`; `rl_code_v1/reward/t15_code_reward.py:16,41,152`; `rl_code_v1/reward/math/t01_math_reward.py:17,224,249`. Semantics everywhere: strict 0/1 correctness (math: equivalence; code: `resolved`), never partial credit.

### 1.11 `T15` (159 hits)
157 hits are env-var names (`T15_OVERLONG_BUFFER`, `T15_MAXRESP`, `T15_CODE_TIMEOUT`, `T15_UNITTEST_SIF`, `T15_DIR`, …) or data_source/file names (`t15_repo_patch`, `t15_unittest_impl`, `t15_code_*.jsonl`, `t15_reward_*`). The two non-name hits: `t01_math_reward_rubric/README.md:86` ("T15 빌더는 `extra_info.index` 로 루브릭을 붙이고, **없으면 즉시 예외**를 낸다") and `t01_math_reward_rubric/t01_math_reward.py:39` ("data_source 가 t01_* 로 시작하면 T15 디스패처가 여기로 보낸다").

### 1.12 Other relevant local config lines (found by supplementary grep)
- `rl_code_v1/verl_example.sh:37-49` — `data.train_batch_size=64`, `max_prompt_length=32768`, `max_response_length=15360`, `truncation=error`, `actor.optim.lr=1e-6`, `actor.ppo_mini_batch_size=32`, **`actor.use_kl_loss=False`**, `rollout.name=vllm`, **`rollout.n=8`**, `gpu_memory_utilization=0.6`; `:51-52` `custom_reward_function.path=…/t15_reward_dispatch.py`, `name=compute_score`; `:61-64` dead-group table "n=4 24.2% n=8 6.3% n=16 0.6%".
- `rl_code_v1/HANDOFF.md:142-150` — "`rollout.n` 은 8 이상" + same table; `:89` core = p̂ in learnable band [0.2, 0.8].
- `rl_code_v1/docs/ENVIRONMENT.md:221` — "배치 104 × `rollout.n=8` = 832 응답".
- No local hits for `lora`, `kl_coef`, `entropy`, `clip`, `importance` (other than README:118), `core_algos`, `v0.9`, `sequence`, `cluster`, `policy`, `load_format`, `target_modules`, `ALGO_CODE_MAP`, `decay`, `schedule`.

### 1.13 Data-schema evidence (parquet / rubric jsonl, inspected with python)
- `rl_code_v1/data/parquet/t15_code_rl_core_{train,val}.parquet` columns: `data_source, prompt, ability, reward_model, extra_info, _source_meta`; **no `agent_name` column** → verl's `default_agent_loop` applies.
- `extra_info` keys (all rows): `index, split, task_tag, rubric_profile, rubrics, variant_type, instance_id, exec_backend, harness, p_hat, p_hat_source, difficulty_0_10, difficulty_band, n_f2p, n_p2p, n_tests, context_bucket, lang, image_name, repo`. Train distribution (6,516 rows): `ability` {swe_patch_longctx 735, code_impl_unittest 5781}; `variant_type` {swe_32k 344, swe_64k 258, swe_128k 133, ut_function 2563, ut_pytest 1963, ut_stdio 1255}; `context_bucket` {0, 32768, 65536, 131072}; `task_tag`=code; `rubric_profile`=code; `difficulty_band`=learnable (100 %).
- Code rubrics (`extra_info.rubrics`, 5–6 criteria/row): `scaffold_rank` ∈ {0,1,2,3,4}, `scaffold_kind`="hint", `verify` ∈ {failing_test, approach, edge_cases, tests_pass, output_format, no_extra, complexity, impl_hint}, `inject`=true, `judge`=false, `reward`=false.
- Math rubrics (`t01_math_reward_rubric/rubrics/rubric_math.jsonl`, 4,911 rows, exactly 3 criteria each): `scaffold_rank` {1: 9822, 2: 4911}, `scaffold_kind` ∈ {calculus, algebra, probability_stats, number_theory, geometry, combinatorics, logic_other}, `verify` ∈ {strategy, subgoal, key_condition} (one each per row), `inject`=true, `judge`=null, `reward`=false, `points` ∈ {3.0, 2.0}.

---

## 2. Step 2 — per-component analysis

### 2.1 GRPO advantage
(a) Local: `algorithm.adv_estimator=grpo` (`verl_example.sh:33`); `rollout.n=8` with the dead-group rationale (`verl_example.sh:48,61-64`; `HANDOFF.md:142-150`); reward design explicitly shaped for group-relative advantage (`REWARD_DESIGN.md:73-88`); data filtered to learnable band because all-correct/all-wrong groups give zero advantage (`README.md:43` (t01), `HANDOFF.md:89`).
(b) UNKNOWN: whether the production run uses the same `n`, batch, lr; whether `use_kl_loss` stays False for the math track (only the code example sets it); whether GRPO's advantage is replaced/augmented by the DDCA advantage term (see 2.5).
(c) Missing: `ALGO_CODE_MAP.md` (0 local hits), the production launch script (only `verl_example.sh` exists and says "그대로 돌리는 게 아니라" :2).

### 2.2 "std on" (advantage std-normalisation)
(a) Local: **no evidence**; all 27 `std` hits are stdout/stderr. Nothing sets `algorithm.norm_adv_by_std_in_grpo`.
(b) UNKNOWN: whether "std on" refers to verl's `norm_adv_by_std_in_grpo=True` (public default, §3.4) or to something inside the missing DDCA patch (public DDCA uses RLOO mean baselines, not std — §3.3).
(c) Missing: `ALGO_CODE_MAP.md`, modified `ray_trainer.py`.

### 2.3 Token-mean loss aggregation
(a) Local: **no evidence** (0 hits for `token.mean`, `token_mean`, `loss_agg`).
(b) UNKNOWN: which term(s) it is meant to govern. Public fact (§3.4): in verl v0.9.0 the GSPO policy loss **ignores `loss_agg_mode` and hard-codes `seq-mean-token-mean`**; `loss_agg_mode` then only affects entropy/KL terms.
(c) Missing: `ALGO_CODE_MAP.md`, production script.

### 2.4 GSPO loss
(a) Local: **no evidence** (0 hits).
(b) UNKNOWN: clip ratios (3e-4/4e-4 per paper/recipe vs default 0.2), whether `clip_ratio_c` is set, whether the project patched GSPO to respect token-mean.
(c) Missing: `ALGO_CODE_MAP.md`.

### 2.5 DDCA
(a) Local semantics (only from scorer contracts): a trainer-side component that (i) partitions each GRPO group into a "correct cluster" using the reward-dict key `answer_match` ∈ {0,1} (`t01_math_reward.py:1150-1153` citing `ray_trainer.py:315`; `t15_code_reward.py:14-18,151-152`; `REWARD_DESIGN.md:224-225`), (ii) derives a **length signal** from that cluster ("길이 신호가 오염된다", "길이 제어가 이 값으로 정답 군집을 만들기" `README.md:56-57`), and (iii) also consumes `score` (post-overlong) and `score_before_overlong` (`t15_code_reward.py:14-18`). The scorer must return pure correctness so that identical answers are not split into different clusters by format/partial credit.
(b) UNKNOWN: the actual formula (penalty coefficient, sigmoid mapping, pass-rate scaling, RLOO vs std baseline), whether it modifies advantages or rewards, how it uses `score_before_overlong`, and its interaction with `norm_adv_by_std_in_grpo`. Upstream verl v0.9.0 contains **no** `answer_match`/`ddca` code (grep of tarball: 0 files) and its `ray_trainer.py:315` is a docstring line inside `RayPPOTrainer.__init__` — the cited line belongs to a modified verl.
(c) Missing: modified `verl/trainer/ppo/ray_trainer.py` (line ~315), `ALGO_CODE_MAP.md`, `T01_MATH_SCORER_LOCATIONS.md §1` (the contract source, `REWARD_DESIGN.md:211`, `t15_code_reward.py:2`).

### 2.6 RUSCA (rubric scaffolding)
(a) Local semantics:
- Rubric criteria are injected into the rollout prompt only ("프롬프트에만", `t01_math_reward.py:11-12`; `README.md:15,18-19`); the reward stays rule-based; advantage is untouched (`MATH_REWARD.md:116-118`).
- Injection is decayed to zero early: "학습 초반 22%만" (`README.md:15`); validated schedule `lam(i=0)`: step 0 → 1.0, step 10 → 0.5, step 12 → 0.0067 ("24% 지점에서 비계 완전 제거"), step 50 → 0 (`MATH_REWARD.md:129-134`); injected criteria counts per variant go 6/5 → 3 → 0.
- A per-profile drop order removes criteria by rank (`MATH_REWARD.md:121-122`): rank 0 `answer_hint/step_hint` first … rank 4 `answer_format/no_skip` last; rubric rows carry `scaffold_rank`, `scaffold_kind`, `verify`, `inject`, `judge`, `reward` tags (§1.13).
- Implemented as a custom verl agent loop `rusca_scaffold_agent` in a package `rusca` (PYTHONPATH), configured via `rusca_agent_loop.yaml` and `+rollout.custom.rusca.{enable,profile,total_steps}` (`README.md:105-111`); `static_pack` must not be set (`README.md:119-120`).
- `calculate_log_probs=False` is mandatory because rollout log-probs are conditioned on the scaffold and would corrupt the importance ratio (`README.md:112,117-118`).
- Measured effect: category rubrics did not beat baseline (10.9 % vs 10.7 %, z=+0.06); per-problem hints did (16.4 %/32.3 %) (`README.md:124-136`).
- Computed consistency check (my inference, not stated locally): the local table matches RuscaRL's sigmoid `λ_step(t)=1/(1+e^{α(t−t0)})` with `t0=0.2`, `α=125`, `total_steps=50`: t=10/50 → 0.5 ✓; t=12/50 → 1/(1+e^{5}) = 0.0067 ✓.
(b) UNKNOWN: the intra-group formula actually used (the table is labelled `lam(i=0)`, i.e. 0-based; the paper's `λ_i=(G−i)/(G−1)` is 1-based); the rounding rule (5 criteria × 0.5 → 3 suggests round-half-up, Python `round(2.5)=2`); exact prompt template used locally; what `profile=math` vs `code` changes beyond the drop order; the meaning of `static_pack`; how `total_steps` maps to `t`.
(c) Missing: `rusca/` package (`rusca_scaffold_agent` agent loop), `rusca_agent_loop.yaml`, `t15_multitask_build.py` (`load_rubrics`, `RUBRIC_TYPE`), `build/rl_validate_rubrics.py`, the "kit" `MATH` profile definition.

### 2.7 Hierarchical sampler
(a) Local: **no evidence** (0 hits for `hierarch`, `sampler`). The only sampling-adjacent facts: difficulty filtering to learnable band before training (`README.md:21-29` rl_code_v1; `HANDOFF.md:89-92`), and per-row fields a sampler could key on: `task_tag`, `variant_type`, `context_bucket`, `difficulty_band`, `p_hat`, `lang`, `ability` (§1.13).
(b) UNKNOWN: hierarchy levels, weights, curriculum rule, and how it is plugged into verl. Note (§3.4): verl v0.9.0 has **no** `data.sampler.class_path`; that key existed in v0.5.0–v0.7.0 and was removed by v0.8.0; v0.9.0's V1 trainer offers `trainer.v1.sampler.custom_sampler.{path,name}` which is a **ReplayBuffer** subclass, not a torch `Sampler`.
(c) Missing: `ALGO_CODE_MAP.md`, `t15_multitask_build.py`, production launch script, any `sampler.py`.

### 2.8 Multi-task reward
(a) Local: `t15_reward_dispatch.py` routes by `data_source` prefix: `t15_repo_patch`/`t15_unittest_impl` → `t15_code_reward` (SWE F2P/P2P ladder or unit-test execution), `t01_*` → `T01_SCORER` (math), `t03_*`/other `t15_*` → the pre-existing `t15_reward_multi.py` at `$T15_DIR` (`:2-6, :31-34, :48-55`). It unions all scorers' keys at import time into one template so every row returns the identical key set (`:15-21, :79-84`), coerces None/NaN/inf/collections to template defaults counting them in `dispatch_none_coerced` (`:94-113`), and raises if a non-code data_source arrives with no base dispatcher (`:124-127`). Contract (all scorers): keys `score`, `answer_match`, `score_before_overlong`; all rows same keys; float/int/str/bool only; deterministic (`t15_code_reward.py:8-12`; `t01_math_reward.py:27-33`). Ladder for code: 0.00/0.05/0.10+0.60·frac^1.5/1.00, P2P multiplier `1−0.75·reg^1.5` (`HANDOFF.md:112-126`, `REWARD_DESIGN.md:8-18`). Infra failures → `infra_excluded=1`, caller must drop them from the batch (`HANDOFF.md:137-140`).
(b) UNKNOWN: the base `t15_reward_multi.py` (its `t03_*`/`t15_longctx_qa` scorers and the 38-key long-context output, `:17-18`), the `_overlong_fields` helper and `t15_reward_v3.py:543~601`, whether the trainer actually drops `infra_excluded` rows (no verl mechanism cited), how per-task reward scales are balanced across tasks.
(c) Missing: `t15_reward_multi.py`, `t15_reward_v3.py`, `T01_MATH_SCORER_LOCATIONS.md`, `t01_math_harness.py` (`참고자료/ex/t01_math_kit/`), `SWE_EXEC_PATHS.md` (`t15_code_harness.py:4`), `synth_T01/src/` (`t01_math_reward.py:44`), T01 document §6/§7-4 (`MATH_REWARD.md:32,148`).

### 2.9 Overlong shaping (cross-cutting)
(a) Local: identical formula in all three scorers (§1.9); default OFF (`T15_OVERLONG_BUFFER=0`); `score = base + penalty`, `penalty ∈ [−PENALTY, 0]`; harness requires `score ∈ [−1, 1]` (`t15_code_harness.py:102`). Public analogue: verl's DAPO reward manager `overlong_reward = min(-exceed_len/overlong_buffer_len * penalty_factor, 0)` with `exceed_len = valid_response_length − (max_resp_len − overlong_buffer_len)` (verl v0.9.0 `verl/workers/reward_manager/dapo.py:122-127`) — same shape as the local formula.
(b) UNKNOWN: whether the production run enables it (example script leaves it commented).

### 2.10 verl version used locally — UNKNOWN (modified tree)
Local line references do not match any upstream tag: `agent_loop.py:1080` (first-row `reward_extra_keys`) is at v0.9.0:1102, v0.8.0:980, v0.7.0:763; `constants_ppo.py:81~103` (env propagation list) is v0.9.0:74-90, v0.8.0:31-47; `ray_trainer.py:315` has no DDCA code upstream. The `+rollout.custom.rusca.*` keys are absent upstream (0 hits in the v0.9.0 tarball). Conclusion: the project runs a fork/patched verl of unknown base version (closest by line drift: between v0.8.0 and v0.9.0).

---

## 3. Step 3 — public definitions

### 3.1 RuscaRL — "Breaking the Exploration Bottleneck: Rubric-Scaffolded Reinforcement Learning for Open-Ended/General LLM Reasoning", Zhou et al., arXiv:2508.16949 (v7, 01 Aug 2026)
Sources: https://arxiv.org/abs/2508.16949 , https://arxiv.org/html/2508.16949v7 (equations extracted from MathML `alttext`).
- Scaffolded policy: `o_i ~ π_θ(·|q, R_S)`, `R_S ⊂ R`; number injected `|R_S| = round(λ_S × |R|)`; criteria are "sample[d] … from the complete rubric set R to form R_S" (selection procedure not further specified) (§4.2).
- **Intra-group (linear) decay**: `λ_group = [λ_1,…,λ_G]`, `λ_i = (G−i)/(G−1)` for the i-th sample of a group of size G (§4.2).
- **Inter-step (temporal, sigmoid) decay**: `λ_step(t) = 1/(1+e^{α(t−t_0)})`, `t ∈ [0,1]` = normalised training progress, `t_0` midpoint, `α` steepness (§4.2).
- **Combined (Eq. 3)**: `λ_S = λ_step(t) × λ_group = [λ_{S,1},…,λ_{S,G}]`, `λ_{S,i} = 1/(1+e^{α(t−t_0)}) × (G−i)/(G−1)`.
- Hyper-parameters (Table 3, Qwen2.5-7B-Instruct): sigmoid `α=125, t_0=0.2` (t_0 = 0.1 for Qwen3-30B-A3B, 0.15 for Llama-3.1-8B, 0.3 for Llama-3.2-3B; App. B.1); intra-group "Linear"; grader Qwen3-32B (non-thinking); RL algorithm GRPO; G = 8 rollouts/prompt; max response 4096; Adam lr 1e-6 constant; batch 64; mini-batch 32; KL loss coef 1e-3; entropy coef 0; 5 epochs.
- **Prompt injection (Box D.2, verbatim)**: "You are a helpful assistant. For this question, please consider the following evaluation criteria: IMPORTANT POINTS TO INCLUDE (you should aim to address these): <<criterion1>> <<criterion2>> <<criterion3>> ... IMPORTANT POINTS TO AVOID (you should not do these): <<criterion1>> <<criterion2>> <<criterion3>> ... Please provide a comprehensive and helpful response that addresses the user's concerns while following the above guidelines. IMPORTANT: Do not mention or reference these evaluation criteria in your response. Do not indicate that you have seen any scoring rubric or evaluation guidelines. Your response should appear natural and spontaneous. Revealing that you have access to evaluation criteria would be considered cheating and is strictly prohibited." If no criteria of a kind exist the corresponding section is omitted (App. D.2).
- **Reward (§4.3)**: per criterion `b_i = G(q,o,c_i) ∈ {0,1}` by an LLM grader (HealthBench grader prompt, Box D.1: returns JSON `explanation`, `criteria_met`); `s = b ⊙ p`; `S = Σ_i s_i / S_total` with `S_total = Σ positive points`; `r_i = S_i` ("We directly adopt this rubric-based score S as our reward"). Grader is given the **full** rubric R, not R_S (Algorithm 1 line 11).
- **Policy update**: GRPO objective with `Â_i = (r_i − mean{r_j})/std{r_j}`; "the log probability computation in training is based on `π_θ(o_{i,t}|q,o_{i,<t})` rather than `π_θ(o_{i,t}|q,R_S,o_{i,<t})`" (§4.3). App. C.6 (Eq. 7) states the theoretically correct ratio is `π_θ(o|q,o_<t)/π_θold(o|q,R_S,o_<t)` but is high-variance; the paper trains with the no-scaffold ratio `π_θ(o|q,o_<t)/π_θold(o|q,o_<t)` — i.e. old log-probs must be **recomputed without the scaffold**, which is exactly why the local README forbids `calculate_log_probs=True`.
- Local deviation from the paper: local reward is rule-based only (rubric tags `judge:null/false`, `reward:false`) — RUSCA locally means scaffolding + decay only, no rubric reward.

### 3.2 GSPO — "Group Sequence Policy Optimization", Qwen team, arXiv:2507.18071
Source: https://arxiv.org/html/2507.18071 (equations from `alttext`).
- Sequence-level ratio (Eq. 4): `s_i(θ) = (π_θ(y_i|x)/π_θold(y_i|x))^{1/|y_i|} = exp( (1/|y_i|) Σ_{t=1}^{|y_i|} log π_θ(y_{i,t}|x,y_{i,<t})/π_θold(y_{i,t}|x,y_{i,<t}) )`.
- Objective (Eq. 5): `J_GSPO(θ) = E_{x, {y_i}~π_θold}[ (1/G) Σ_i min( s_i(θ) Â_i , clip(s_i(θ), 1−ε, 1+ε) Â_i ) ]`, `Â_i = (r(x,y_i) − mean{r(x,y_i)})/std{r(x,y_i)}` — clipping is applied to whole sequences.
- GSPO-token variant: `s_{i,t}(θ) = sg[s_i(θ)] · π_θ(y_{i,t}|x,y_{i,<t}) / sg[π_θ(y_{i,t}|x,y_{i,<t})]` (numerically equal to GSPO when all token advantages equal the sequence advantage).
- Experiments: GSPO clip ranges 3e-4 (left) / 4e-4 (right); GRPO baseline 0.2 / 0.27. Contrast: GRPO's token-level `w_{i,t}` accumulates high-variance noise; GSPO uses one weight per sequence.

### 3.3 DDCA — public method found
"Think Dense, Not Long: Dynamic Decoupled Conditional Advantage for Efficient Reasoning", Keqin Peng, Yuanxin Ouyang, Xuebo Liu, Zhiliang Tian, Ruijian Han, Yancheng Yuan, Liang Ding, arXiv:2602.02099v1 (2 Feb 2026). Sources: https://arxiv.org/abs/2602.02099 , https://arxiv.org/html/2602.02099v1 . Searches "DDCA reinforcement learning LLM length reward difficulty-aware", "DDCA GRPO answer cluster length control", "DDCA difficulty length … arXiv 2025" all resolve to this paper; no other "DDCA" RL method surfaced.
- Motivation: two failures of naive length penalties in group-relative RL — (i) *dilution of the length baseline* (incorrect responses with zero length reward depress the group baseline, over-penalising correct ones), (ii) *difficulty–penalty mismatch* (static penalty suppresses needed reasoning on hard prompts).
- Total advantage (Eq. 9): `A_i = A_i^acc − β · A_i^len`, β = global penalty strength, RLOO for both parts; `A_i^acc = r_i^acc − (1/(N−1)) Σ_{j≠i} r_j^acc`.
- Correct cluster `C = { y_j | r_j^acc = 1 }`, `n = |C|`, N group size; z-score within C: `z_i = (|y_i| − μ_C)/σ_C`, `μ_C = (1/|C|) Σ_{y_j∈C} |y_j|`; length reward (Eq. 12): `r_i^len = Sigmoid(z_i) = 1/(1+e^{−z_i}) ∈ (0,1)`.
- Length advantage (Eq. 13): `A_i^len = (n/N) · ( r_i^len − (1/(n−1)) Σ_{j∈C, j≠i} r_j^len )` for `y_i ∈ C` ("Difficulty" × "Conditional RLOO"); `A_i^len = 0` for `y_i ∉ C`. Pass-rate `ρ = n/N` scales the penalty (→0 on hard prompts, →1 on easy ones).
- Setup: GRPO/RLOO, DeepSeek-R1-Distill-Qwen-1.5B and DeepScaleR-1.5B-Preview, `β ∈ {0.2,0.3,0.5}` (default 0.3), KL 1e-3, lr 2e-6, temp 0.6, top-p 0.95, max 16K tokens; benchmarks GSM8K, MATH500, AMC23, AIME25.
- Match with local usage: the local scorers' insistence that `answer_match` be a pure 0/1 correctness flag "because DDCA forms the correct cluster from it and a length signal would be polluted" is exactly the role of `r^acc` / cluster `C` in Eq. 12-13. Whether the local implementation uses the sigmoid z-score, the `n/N` factor, RLOO baselines, or `β` remains UNKNOWN.

### 3.4 verl v0.9.0 config keys (line numbers from the v0.9.0 tarball; paths under https://github.com/volcengine/verl/tree/v0.9.0/)
| Key | Default / definition | Citation |
|---|---|---|
| `algorithm.adv_estimator` | `gae`; set `grpo` | `verl/trainer/config/ppo_trainer.yaml:73-74`; enum `verl/trainer/ppo/core_algos.py:97-108` (gae, grpo, reinforce_plus_plus, …, rloo, grpo_passk, grpo_vectorized, …) |
| `algorithm.norm_adv_by_std_in_grpo` | `True` "Whether to normalize advantages by std (specific to GRPO)" | `ppo_trainer.yaml:76-77`; `core_algos.py:268-273, 319-328`: `scores[i] = (scores[i] − id2mean)/(id2std + epsilon)` if True else mean-only; `epsilon=1e-6`; single-sample groups get mean 0/std 1 (:315-317); wired in `verl/trainer/ppo/ray_trainer.py:1638-1648` via `config.algorithm.get("norm_adv_by_std_in_grpo", True)`; docs `docs/algo/grpo.md:62` (False = Dr.GRPO) |
| `actor_rollout_ref.actor.loss_agg_mode` | `token-mean`; options `token-mean, token-sum, seq-mean-token-sum, seq-mean-token-mean, seq-mean-token-sum-norm` | `verl/trainer/config/actor/actor.yaml:85-86`; `core_algos.py:1170-1175`: token-mean = `masked_sum(loss)/batch_num_tokens * dp_size`; seq-mean-token-mean :1194-1200; docs `docs/algo/grpo.md:41` ("All GRPO example scripts … use token-mean") |
| `actor_rollout_ref.actor.policy_loss.loss_mode=gspo` | default `"vanilla"` (yaml comment lists only vanilla/clip-cov/kl-cov/gpg) but registry has `gspo` | `actor.yaml:60-61`; `core_algos.py:1545-1546` `@register_policy_loss("gspo") def compute_policy_loss_gspo`; other registered: vanilla :1285, dppo_tv :1379, dppo_kl :1460, sapo :1621, gpg :1706, clip_cov :1742, kl_cov :1847, geo_mean :1927, dro :2013, cispo :2046, bypass_mode :2412 |
| GSPO implementation | `negative_approx_kl = log_prob − old_log_prob` (:1578); `seq_lengths = sum(response_mask).clamp(min=1)` (:1583); `negative_approx_kl_seq = Σ(kl·mask)/seq_lengths` (:1584); `log_seq_importance_ratio = log_prob − log_prob.detach() + negative_approx_kl_seq.detach()` (:1589, GSPO-token form), clamped `max=10.0` (:1590); `seq_importance_ratio = exp(...)` (:1593); `pg_losses2 = −adv · clamp(ratio, 1−clip_ratio_low, 1+clip_ratio_high)`, `max(pg_losses1, pg_losses2)` (:1595-1597); **`pg_loss = agg_loss(..., loss_agg_mode="seq-mean-token-mean", ...)` hard-coded (:1603-1606)** — the function's `loss_agg_mode` argument (default `"seq-mean-token-mean"`, :1551) and `actor.loss_agg_mode` are not used for the policy term | `core_algos.py:1545-1612` |
| where `loss_agg_mode` still matters | entropy term `agg_loss(entropy, loss_agg_mode=loss_agg_mode)` and KL term `agg_loss(kld, loss_agg_mode=config.loss_agg_mode)` | `verl/workers/utils/losses.py:124-125, 136-137` |
| GSPO recipe | `policy_loss.loss_mode=gspo`, `loss_agg_mode=seq-mean-token-mean`, `clip_ratio_low=3e-4`, `clip_ratio_high=4e-4`, `clip_ratio_c=10.0`; script also `algorithm.adv_estimator=grpo`, `use_kl_loss=False` | `examples/gspo_trainer/README.md:1-21`, `examples/gspo_trainer/run_qwen3_8b_fsdp.sh` |
| `actor.clip_ratio / clip_ratio_low / clip_ratio_high / clip_ratio_c` | 0.2 / 0.2 / 0.2 / 3.0 | `actor.yaml:35-42, 82-83` |
| `actor.use_kl_loss` / `kl_loss_coef` / `kl_loss_type` | `false` ("True for GRPO") / `0.001` / `low_var_kl` | `actor.yaml:102-103, 112-116`; docs `docs/algo/grpo.md:45-47` |
| `actor.entropy_coeff` | `0` | `actor.yaml:92-93` |
| `actor.ppo_epochs` | 1 | `actor.yaml:118-119` |
| `data.sampler.class_path/class_name` | **absent in v0.9.0** (`verl/trainer/config/data/legacy_data.yaml` has no `sampler:`; `verl/trainer/ppo/utils.py:140-170` `create_rl_sampler` only uses `data.shuffle`/`data.seed` → `RandomSampler`/`SequentialSampler`). Present in v0.5.0–v0.7.0: `legacy_data.yaml:110-117` (v0.7.0) "the path to the module containing a curriculum class which implements the AbstractSampler interface"; `main_ppo.py:411-425` (v0.7.0): `load_extern_object(class_path, class_name)`, instantiated as `cls(data_source=dataset, data_config=data_config)`, must be `AbstractSampler`, requires `dataloader_num_workers == 0`. Removed by v0.8.0 (`main_ppo.py:348` has no class_path branch). | tarball + `raw.githubusercontent.com/volcengine/verl/{v0.5.0,v0.6.0,v0.7.0,v0.8.0}/…` |
| v0.9.0 custom sampler | `trainer.use_v1: true` (`ppo_trainer.yaml:221-222`); `trainer.v1.sampler.{max_off_policy_threshold: 8, max_off_policy_strategy: drop, sync_refill_failed_groups: False, custom_sampler.path/name: null, sampler_kwargs: {}}` (`ppo_trainer.yaml:249-272`); consumed by `verl/trainer/ppo/v1/trainer_base.py:142-175` `_build_replay_buffer`: `load_extern_type(path, name)` must be a `ReplayBuffer` subclass (replay-buffer sampling, not a dataset `Sampler`) | |
| `data.custom_cls.path/name` | null/null — custom dataset class, must subclass `torch.utils.data.Dataset` | `legacy_data.yaml:105-113`; `verl/utils/dataset/rl_dataset.py:578-589` |
| `data.shuffle` / `data.seed` / `filter_overlong_prompts` / `truncation` | True / null / False / error | `legacy_data.yaml:66-71, 82-83, 91-92` |
| `rollout.n` | 1 "> 1 for grpo" | `verl/trainer/config/rollout/rollout.yaml:126-127` |
| `rollout.agent.agent_loop_config_path` | null; YAML list of `{name, _target_, **kwargs}` entries (Hydra instantiate) | `rollout.yaml:247-257`; loaded `verl/experimental/agent_loop/agent_loop.py:548-553` (`OmegaConf.load`, registry keyed by `name`) |
| `rollout.agent.default_agent_loop` | `single_turn_agent` "default agent loop to use if `agent_name` not set in RL dataset" | `rollout.yaml:244-245`; `agent_loop.py:624-626` (fills `non_tensor_batch["agent_name"]`); `@register(agent_name)` decorator :486-491; `single_turn_agent` registered in `verl/experimental/agent_loop/single_turn_agent_loop.py:28`, `tool_agent` in `tool_agent_loop.py:99` |
| `rollout.agent.num_workers` | 8 | `rollout.yaml:241-242` |
| reward extra-info aggregation | `reward_extra_keys = list(reward_extra_infos[0].keys()); non_tensor_batch[key] = np.array([info[key] …])` — keys taken from the **first sample** (the crash mode the local dispatcher guards against) | `agent_loop.py:1101-1104` (v0.8.0:980, v0.7.0:763) |
| `rollout.calculate_log_probs` | yaml `True` (`rollout.yaml:231-233`, comment: needed for Truncated Importance Sampling) but dataclass default `False` (`verl/workers/config/rollout.py:219`); when True the trainer fetches `rollout_log_probs` and logs rollout-vs-actor diff metrics (`trainer_base.py:1507-1508, 1535`); "bypass mode" sets `old_log_probs = rollout_log_probs` (`trainer_base.py:1482-1491`); otherwise `old_log_probs` are recomputed by the actor (`trainer_base.py:1503-1511`) | |
| `rollout.load_format` | `dummy`; "safetensors (for huge model, and set use_shm=True); dummy: randomly init" | `rollout.yaml:98-100` |
| LoRA: `model.lora_rank / lora_alpha / target_modules / exclude_modules` | 0 ("Set to positive value to enable LoRA (e.g., 32)") / 16 / `all-linear` / null | `verl/trainer/config/model/hf_model.yaml:42-52` |
| LoRA requirements | `rollout.load_format="safetensors"` **required**; `lora_rank ≥ 32` recommended; `rollout.layered_summon=True` for large models; `model.use_shm=True`; raise lr by ~10× | `docs/advance/ppo_lora.rst:35-37, 52, 171-172, 183, 197`; `rollout.yaml:102-103` (`layered_summon: False`); `hf_model.yaml:18-19` (`use_shm: False`); https://verl.readthedocs.io/en/latest/advance/ppo_lora.html |
| `custom_reward_function.path / name` | null / `compute_score` | `verl/trainer/config/reward/reward.yaml:7-13`; `reward.num_workers: 8` :4-5 |
| verl docs | https://verl.readthedocs.io/en/latest/algo/grpo.html , https://verl.readthedocs.io/en/latest/advance/agent_loop.html , https://verl.readthedocs.io/en/latest/examples/config.html (the readthedocs `algo/gspo.html` URL returns 404; GSPO is documented in `examples/gspo_trainer/README.md`) | |

---

## 4. Evidence table

| Component | Local evidence | Public definition | UNKNOWN items |
|---|---|---|---|
| GRPO advantage | `verl_example.sh:33` `adv_estimator=grpo`; `rollout.n=8` :48 (+ dead-group table :61-64, `HANDOFF.md:142-150`); reward ladder designed for group-relative advantage `REWARD_DESIGN.md:73-88`; learnable-band data filtering `README.md(t01):43`, `HANDOFF.md:89` | verl `compute_grpo_outcome_advantage` `core_algos.py:268-330`; RuscaRL/GSPO both use `Â_i=(r−mean)/std` | production n/batch/lr; interaction with DDCA advantage |
| std on | none (all `std` hits are stdout/stderr) | `algorithm.norm_adv_by_std_in_grpo: True` `ppo_trainer.yaml:77`, `core_algos.py:325-326`; False = Dr.GRPO (`docs/algo/grpo.md:62`) | whether "std on" = this flag; DDCA (public) uses RLOO not std |
| Token-mean | none | `actor.loss_agg_mode: token-mean` `actor.yaml:86`; formula `core_algos.py:1170-1175`; GSPO ignores it for the pg term (`core_algos.py:1603-1606`), still used for entropy/KL (`losses.py:124-137`) | which term the project means; whether GSPO was patched |
| GSPO loss | none | arXiv 2507.18071 Eq. 4-5 (`s_i=(π_θ/π_old)^{1/|y_i|}`, sequence clip, ε 3e-4/4e-4); verl `policy_loss.loss_mode=gspo` `core_algos.py:1545-1612`; recipe `examples/gspo_trainer/README.md:17-21` | clip ratios used; `clip_ratio_c`; KL/entropy settings |
| DDCA | `answer_match` must be pure 0/1 because DDCA builds the correct cluster and a length signal from it: `t01_math_reward.py:4-8,1150-1153` (cites `ray_trainer.py:315`), `t15_code_reward.py:14-18,151-152`, `REWARD_DESIGN.md:224-225`, `README.md(t01):56-57`; also consumes `score`, `score_before_overlong` | arXiv 2602.02099 (Peng et al., Feb 2026): `A_i = A_i^acc − β·A_i^len`; `C={r^acc=1}`; `r^len=Sigmoid((|y|−μ_C)/σ_C)`; `A^len=(n/N)·(r^len − RLOO mean over C)`, 0 outside C; β∈{0.2,0.3,0.5} | local formula/β/sigmoid/pass-rate scaling; the patched `ray_trainer.py`; interplay with std-norm |
| RUSCA | scaffold injected in prompt only, rule reward unchanged, advantage untouched (`t01_math_reward.py:11-12`, `MATH_REWARD.md:114-118`, `README.md(t01):15,18-19`); schedule table `MATH_REWARD.md:129-134` (1.0/0.5/0.0067/0 at steps 0/10/12/50 of 50; "22 %"/"24 %"); drop-order ranks `MATH_REWARD.md:121-122`; rubric schema with `scaffold_rank/kind`, `verify`, `inject`, `judge`, `reward` (`README.md(t01):76-81`, parquet/jsonl inspection); launch keys `README.md(t01):105-114`; `calculate_log_probs=False` rationale :117-118; `static_pack` :119-120; measured effect :124-136 | arXiv 2508.16949: `λ_i=(G−i)/(G−1)`; `λ_step(t)=1/(1+e^{α(t−t0)})`; `λ_{S,i}=λ_step·λ_i`; `|R_S|=round(λ_S|R|)`; α=125, t0=0.2, G=8; Box D.2 prompt; reward = LLM-graded rubric score (local deviates: rule reward); training log-probs computed without R_S (§4.3, App. C.6) | local intra-group formula (0-based `lam(i=0)`), rounding rule, local prompt template, `profile` semantics, `static_pack`, `total_steps`→t mapping; `rusca` package & `rusca_agent_loop.yaml` missing |
| Hierarchical sampler | none; only sampler-able fields exist: `task_tag`, `variant_type`, `context_bucket`, `difficulty_band`, `p_hat`, `lang`, `ability` (parquet `extra_info`) | verl v0.9.0 has no `data.sampler.class_path` (removed after v0.7.0; v0.7.0 `legacy_data.yaml:110-117`, `main_ppo.py:411-425` = `AbstractSampler(data_source, data_config)`, `dataloader_num_workers=0`); v0.9.0 offers `trainer.v1.sampler.custom_sampler` (ReplayBuffer subclass, `trainer_base.py:142-175`) | levels/weights/curriculum; verl integration path |
| Multi-task reward | dispatcher by `data_source` prefix with key-union template and None-coercion `t15_reward_dispatch.py:2-21,31-34,48-55,79-129`; contract keys `score/answer_match/score_before_overlong` (`t15_code_reward.py:8-18`, `t01_math_reward.py:27-33`, `t15_code_harness.py:96-102`); code ladder `HANDOFF.md:112-126`; `infra_excluded` must be dropped by caller `HANDOFF.md:137-140` | verl `custom_reward_function.path/name` (`reward.yaml:7-13`); extra-info keys from first sample (`agent_loop.py:1101-1104`) | `t15_reward_multi.py` (t03/longctx scorers, 38-key output), `t15_reward_v3.py:543~601`, `_overlong_fields`, task-weighting, infra-row dropping mechanism |
| Overlong shaping | identical formula in 3 scorers, default off (`t01_math_reward.py:1102-1122`, `t15_code_reward.py:86-102`, `math/t01_math_reward.py:241-253`; env `verl_example.sh:18-20`) | verl DAPO manager `dapo.py:122-127` same shape | whether enabled in production |
| verl version | line refs `agent_loop.py:1080`, `constants_ppo.py:81~103`, `ray_trainer.py:315` match no tag (v0.9.0: 1102 / 74-90 / docstring) | — | base version of the fork |

---

## 5. Referenced-but-missing artifacts (consolidated)
`t15_reward_multi.py` (`$T15_DIR=/scratch/r919a13/data/T15_longctx`, `t15_reward_dispatch.py:34,48`) · `t15_multitask_build.py` / `load_rubrics()` / `RUBRIC_TYPE` (`README.md(t01):72,97-98`) · `rusca/` package, `rusca_scaffold_agent`, `rusca_agent_loop.yaml`, `rollout.custom.rusca.*` (`README.md(t01):105-111`) · `T01_MATH_SCORER_LOCATIONS.md §1` (`REWARD_DESIGN.md:211`, `t15_code_reward.py:2`) · `ALGO_CODE_MAP.md` (0 local hits) · `t01_math_harness.py` in `참고자료/ex/t01_math_kit/` (`MATH_REWARD.md:109`, `math_fixture.py:3`, `t15_code_harness.py:2`) · `t15_reward_v3.py:543~601` and dispatcher `_overlong_fields` (`t01_math_reward.py:1103`) · `build/rl_validate_rubrics.py` (`MATH_REWARD.md:125`) · `build/math_fixture.py` (`MATH_REWARD.md:90,105`) · `SWE_EXEC_PATHS.md §7` (`t15_code_harness.py:4`) · `synth_T01/src/` (`t01_math_reward.py:44`) · T01 document §6, §7-4 (`MATH_REWARD.md:32,148`) · the kit `MATH` profile (`MATH_REWARD.md:120`) · `rl_5k_ko.jsonl`/`rl_5k_en.jsonl` (HF `evergyu/t01-math-rl-5k`, `README.md(t01):16,23-25`) · patched verl files `ray_trainer.py:315`, `agent_loop.py:1080`, `constants_ppo.py:81~103` · original bundles `t15_rl_bundle.tar.gz`, `t01_math_kit.tar.gz`, `swe_code_kit.tar.gz`.

## Sources
- RuscaRL: https://arxiv.org/abs/2508.16949 · https://arxiv.org/html/2508.16949v7 · https://www.emergentmind.com/topics/rubric-scaffolded-reinforcement-learning-ruscarl · https://huggingface.co/papers/2508.16949
- GSPO: https://arxiv.org/html/2507.18071
- DDCA: https://arxiv.org/abs/2602.02099 · https://arxiv.org/html/2602.02099v1
- verl v0.9.0 source (tarball https://github.com/volcengine/verl/archive/refs/tags/v0.9.0.tar.gz): `verl/trainer/config/ppo_trainer.yaml`, `verl/trainer/config/actor/actor.yaml`, `verl/trainer/config/rollout/rollout.yaml`, `verl/trainer/config/model/hf_model.yaml`, `verl/trainer/config/data/legacy_data.yaml`, `verl/trainer/config/reward/reward.yaml`, `verl/trainer/ppo/core_algos.py`, `verl/trainer/ppo/ray_trainer.py`, `verl/trainer/ppo/utils.py`, `verl/trainer/ppo/v1/trainer_base.py`, `verl/experimental/agent_loop/agent_loop.py`, `verl/workers/utils/losses.py`, `verl/workers/reward_manager/dapo.py`, `verl/trainer/constants_ppo.py`, `docs/algo/grpo.md`, `docs/advance/ppo_lora.rst`, `examples/gspo_trainer/README.md`; older tags via https://raw.githubusercontent.com/volcengine/verl/{v0.5.0,v0.6.0,v0.7.0,v0.8.0}/…
- verl docs: https://verl.readthedocs.io/en/latest/advance/ppo_lora.html · https://verl.readthedocs.io/en/latest/algo/grpo.html · https://verl.readthedocs.io/en/latest/advance/agent_loop.html · https://verl.readthedocs.io/en/latest/examples/config.html

## key_facts
[
 {
  "claim": "Local sources contain zero hits for gspo, token.mean/token_mean, norm_adv, hierarch, sampler and multi.task; GSPO, token-mean, std-normalisation and the hierarchical sampler have no local evidence.",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/step1_grep.txt (hit counts: gspo 0, token.mean 0, token_mean 0, norm_adv 0, hierarch 0, sampler 0, multi.task 0)"
 },
 {
  "claim": "The only local GRPO config lines are algorithm.adv_estimator=grpo, actor.use_kl_loss=False, rollout.n=8, lr=1e-6, ppo_mini_batch_size=32 in the example script.",
  "evidence": "sources/rl_code_v1/verl_example.sh:33,44-48"
 },
 {
  "claim": "rollout.n must be >= 8 because groups with all-success/all-fail have zero advantage: n=4 24.2%, n=8 6.3%, n=16 0.6%.",
  "evidence": "sources/rl_code_v1/verl_example.sh:61-64; sources/rl_code_v1/HANDOFF.md:142-150"
 },
 {
  "claim": "RUSCA launch uses default_agent_loop=rusca_scaffold_agent, agent_loop_config_path=rusca_agent_loop.yaml, +rollout.custom.rusca.{enable,profile,total_steps}, calculate_log_probs=False, custom_reward_function.name=compute_score_dict, with PYTHONPATH pointing at a missing 'rusca' package.",
  "evidence": "sources/t01_math_reward_rubric/README.md:105-114"
 },
 {
  "claim": "calculate_log_probs=True is forbidden with RUSCA because rollout log-probs are conditioned on the scaffold and would break the importance ratio; static_pack must not be set.",
  "evidence": "sources/t01_math_reward_rubric/README.md:117-120"
 },
 {
  "claim": "Locally, the rubric scaffold is injected into the prompt only during roughly the first 22% of training; the reward is rule-based end-to-end and the scorer never reads rubrics; advantage is not touched.",
  "evidence": "sources/t01_math_reward_rubric/README.md:15,18-19; sources/t01_math_reward_rubric/t01_math_reward.py:11-12; sources/rl_code_v1/docs/MATH_REWARD.md:116-118"
 },
 {
  "claim": "Validated local decay table lam(i=0): step 0 -> 1.0000, step 10 -> 0.5000, step 12 -> 0.0067 (scaffold fully removed at the 24% point), step 50 -> 0; injected criteria per variant 6 6 6 5 6 5 -> 3 3 3 3 3 3 -> 0.",
  "evidence": "sources/rl_code_v1/docs/MATH_REWARD.md:129-134"
 },
 {
  "claim": "The local decay values numerically reproduce RuscaRL's sigmoid lambda_step(t)=1/(1+e^{alpha(t-t0)}) with alpha=125, t0=0.2 over 50 steps (t=0.2 -> 0.5; t=0.24 -> 1/(1+e^5)=0.0067). This is a computed consistency check, not a statement in the files.",
  "evidence": "sources/rl_code_v1/docs/MATH_REWARD.md:129-134 vs arXiv 2508.16949 Sec. 4.2 and Table 3"
 },
 {
  "claim": "Math-profile scaffold drop order: answer_hint/step_hint(0) -> strategy/subgoal(1) -> key_condition(2) -> show_work/self_check(3) -> answer_format/no_skip(4); rubric_profile='math'.",
  "evidence": "sources/rl_code_v1/docs/MATH_REWARD.md:120-122"
 },
 {
  "claim": "Rubric rows follow the load_rubrics() schema of the missing t15_multitask_build.py: {index, criteria:[{criterion, points, tags:{judge, inject, scaffold_rank, scaffold_kind, verify, reward}}]}, joined on extra_info.index == uid; the builder raises if a rubric is missing.",
  "evidence": "sources/t01_math_reward_rubric/README.md:72-91,95-100"
 },
 {
  "claim": "Math rubric file has 4,911 rows with exactly 3 criteria each; tags scaffold_rank in {1,2}, verify in {strategy, subgoal, key_condition}, inject=true, judge=null, reward=false, points in {3.0, 2.0}. Code parquet rubrics have 5-6 criteria with scaffold_rank 0-4, scaffold_kind='hint', verify in {failing_test, approach, edge_cases, tests_pass, output_format, no_extra, complexity, impl_hint}.",
  "evidence": "python aggregation of sources/t01_math_reward_rubric/rubrics/rubric_math.jsonl and sources/rl_code_v1/data/parquet/t15_code_rl_core_train.parquet extra_info.rubrics"
 },
 {
  "claim": "DDCA locally: answer_match must be a pure 0/1 correctness flag because DDCA forms the correct-answer cluster from it (cited as ray_trainer.py:315) and mixing penalties/partial credit would pollute the length signal; DDCA reads score, answer_match, score_before_overlong.",
  "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:4-8,1150-1153; sources/rl_code_v1/reward/t15_code_reward.py:14-18,151-152; sources/rl_code_v1/docs/REWARD_DESIGN.md:224-225"
 },
 {
  "claim": "DDCA is a public method: 'Think Dense, Not Long: Dynamic Decoupled Conditional Advantage for Efficient Reasoning', Peng et al., arXiv:2602.02099 (Feb 2026): A_i = A_i^acc - beta*A_i^len; C={r^acc=1}; r_i^len = Sigmoid((|y_i|-mu_C)/sigma_C); A_i^len = (n/N)*(r_i^len - RLOO mean over C) for y_i in C, else 0; beta in {0.2,0.3,0.5}.",
  "evidence": "https://arxiv.org/html/2602.02099v1 Eq. 9, 12, 13 (extracted to data/processed/analysis/ddca_v1.txt)"
 },
 {
  "claim": "RuscaRL (arXiv 2508.16949) scaffolding: lambda_i=(G-i)/(G-1); lambda_step(t)=1/(1+e^{alpha(t-t0)}); lambda_{S,i}=lambda_step(t)*lambda_i (Eq. 3); |R_S|=round(lambda_S*|R|); Table 3: alpha=125, t0=0.2, G=8, lr 1e-6, batch 64, mini 32, KL loss coef 1e-3, entropy 0, grader Qwen3-32B.",
  "evidence": "https://arxiv.org/html/2508.16949v7 Sec. 4.2 and Appendix B.1 Table 3 (extracted to data/processed/analysis/ruscarl_v7.txt)"
 },
 {
  "claim": "RuscaRL injects criteria with the Box D.2 template ('You are a helpful assistant. For this question, please consider the following evaluation criteria: IMPORTANT POINTS TO INCLUDE ... IMPORTANT POINTS TO AVOID ... Do not mention or reference these evaluation criteria ...'), rewards with an LLM grader (b_i in {0,1}, s=b*p, S=sum s_i/S_total, r_i=S_i), and computes training log-probs without the scaffold (pi_theta(o|q,o<t) rather than pi_theta(o|q,R_S,o<t)).",
  "evidence": "https://arxiv.org/html/2508.16949v7 Appendix D.2, Sec. 4.3, Appendix C.6"
 },
 {
  "claim": "GSPO (arXiv 2507.18071): s_i(theta) = (pi_theta(y_i|x)/pi_old(y_i|x))^{1/|y_i|} = exp(mean_t log ratio); J_GSPO = E[(1/G) sum_i min(s_i A_i, clip(s_i,1-eps,1+eps) A_i)]; clipping ranges 3e-4/4e-4 vs GRPO 0.2/0.27.",
  "evidence": "https://arxiv.org/html/2507.18071 Eq. 4-5 and experimental setup (extracted to data/processed/analysis/gspo.txt)"
 },
 {
  "claim": "verl v0.9.0 GSPO policy loss hard-codes loss_agg_mode='seq-mean-token-mean' in its agg_loss call, so actor.loss_agg_mode=token-mean does not affect the GSPO policy term; loss_agg_mode still governs entropy and KL aggregation.",
  "evidence": "data/processed/analysis/verl_src/verl-0.9.0/verl/trainer/ppo/core_algos.py:1545-1612 (agg_loss call at 1603-1606); verl/workers/utils/losses.py:124-125,136-137"
 },
 {
  "claim": "verl v0.9.0 defaults: algorithm.adv_estimator=gae, norm_adv_by_std_in_grpo=True (std division with epsilon=1e-6; False = mean-only), actor.loss_agg_mode=token-mean, policy_loss.loss_mode=vanilla, clip_ratio 0.2, use_kl_loss=false, kl_loss_coef=0.001, kl_loss_type=low_var_kl, entropy_coeff=0.",
  "evidence": "verl-0.9.0/verl/trainer/config/ppo_trainer.yaml:73-77; verl/trainer/config/actor/actor.yaml:35-42,60-61,85-86,92-93,102-103,112-116; verl/trainer/ppo/core_algos.py:268-273,319-328"
 },
 {
  "claim": "verl v0.9.0 has no data.sampler.class_path/class_name; create_rl_sampler only uses data.shuffle/data.seed. The key existed in v0.5.0-v0.7.0 (AbstractSampler(data_source, data_config), dataloader_num_workers must be 0) and was removed by v0.8.0; v0.9.0's V1 trainer offers trainer.v1.sampler.custom_sampler.{path,name} + sampler_kwargs, which must be a ReplayBuffer subclass.",
  "evidence": "verl-0.9.0/verl/trainer/ppo/utils.py:140-170; verl-0.9.0/verl/trainer/config/ppo_trainer.yaml:221-222,249-272; verl-0.9.0/verl/trainer/ppo/v1/trainer_base.py:142-175; raw v0.7.0 legacy_data.yaml:110-117 and main_ppo.py:411-425; raw v0.8.0 main_ppo.py:348"
 },
 {
  "claim": "verl v0.9.0 agent loop: rollout.agent.agent_loop_config_path (null; YAML list of {name,_target_,kwargs}) is loaded into a registry; rollout.agent.default_agent_loop=single_turn_agent is used when the dataset has no agent_name field; reward_extra_info keys are taken from the first sample.",
  "evidence": "verl-0.9.0/verl/trainer/config/rollout/rollout.yaml:241-257; verl/experimental/agent_loop/agent_loop.py:486-491,548-553,624-626,1101-1104"
 },
 {
  "claim": "verl v0.9.0 LoRA keys: model.lora_rank=0 (positive enables), lora_alpha=16, target_modules=all-linear, exclude_modules=null; docs require rollout.load_format=safetensors, recommend lora_rank>=32, layered_summon=True and use_shm=True; rollout.load_format default is dummy.",
  "evidence": "verl-0.9.0/verl/trainer/config/model/hf_model.yaml:42-52; verl/trainer/config/rollout/rollout.yaml:98-103; docs/advance/ppo_lora.rst:35-37,52,171-172,197"
 },
 {
  "claim": "verl v0.9.0 rollout.calculate_log_probs is True in rollout.yaml but False in the RolloutConfig dataclass; when True the trainer fetches rollout_log_probs for debug metrics, and bypass mode sets old_log_probs=rollout_log_probs; otherwise old_log_probs are recomputed by the actor.",
  "evidence": "verl-0.9.0/verl/trainer/config/rollout/rollout.yaml:231-233; verl/workers/config/rollout.py:219; verl/trainer/ppo/v1/trainer_base.py:1482-1491,1503-1511,1535"
 },
 {
  "claim": "verl v0.9.0 custom_reward_function keys: path=null, name=compute_score; rollout.n default 1 ('> 1 for grpo').",
  "evidence": "verl-0.9.0/verl/trainer/config/reward/reward.yaml:7-13; verl/trainer/config/rollout/rollout.yaml:126-127"
 },
 {
  "claim": "The project's verl is a patched tree of unknown base version: local references agent_loop.py:1080, constants_ppo.py:81~103 and ray_trainer.py:315 match no upstream tag (v0.9.0 has them at agent_loop.py:1102 and constants_ppo.py:74-90; ray_trainer.py:315 is a docstring), and upstream v0.9.0 contains no answer_match/ddca/rusca code or rollout.custom.rusca keys.",
  "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:1076,1082,1151; sources/rl_code_v1/reward/t15_reward_dispatch.py:17; curl grep of raw.githubusercontent.com verl tags v0.5.0-v0.9.0; grep -rli over verl-0.9.0 tarball (0 files for answer_match, ddca, rusca)"
 },
 {
  "claim": "Multi-task reward dispatcher wraps the missing t15_reward_multi.py (default T15_DIR=/scratch/r919a13/data/T15_longctx): t15_repo_patch/t15_unittest_impl -> code scorer, t01_* -> T01_SCORER, t03_*/other t15_* -> base; it unions all scorers' keys at import time and coerces None/NaN/inf to template defaults.",
  "evidence": "sources/rl_code_v1/reward/t15_reward_dispatch.py:2-6,15-21,31-34,48-55,79-84,94-129"
 },
 {
  "claim": "All scorers share the contract: required keys score/answer_match/score_before_overlong, identical key set every row, float/int/str/bool only, deterministic; harness checks answer_match in {0,1} and score in [-1,1].",
  "evidence": "sources/rl_code_v1/reward/t15_code_reward.py:8-18; sources/t01_math_reward_rubric/t01_math_reward.py:27-33; sources/rl_code_v1/harness/t15_code_harness.py:94-102"
 },
 {
  "claim": "Overlong shaping (default off, T15_OVERLONG_BUFFER=0): exceed = valid_len - (max_len - BUFFER); frac = min(1, exceed/BUFFER); penalty = -frac*T15_OVERLONG_PENALTY; score = base + penalty; same formula as t15_reward_v3.py:543~601 and analogous to verl's DAPO overlong_reward.",
  "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:1077-1079,1102-1122; sources/rl_code_v1/reward/t15_code_reward.py:86-102; verl-0.9.0/verl/workers/reward_manager/dapo.py:122-127"
 },
 {
  "claim": "Training parquet rows carry no agent_name column; extra_info includes index, task_tag, rubric_profile, rubrics, variant_type (swe_32k/64k/128k, ut_function/ut_pytest/ut_stdio), context_bucket, p_hat, difficulty_band (all 'learnable') - the only fields a hierarchical sampler could key on locally.",
  "evidence": "python inspection of sources/rl_code_v1/data/parquet/t15_code_rl_core_train.parquet and t15_code_rl_core_val.parquet"
 },
 {
  "claim": "Referenced-but-missing artifacts: t15_reward_multi.py, t15_multitask_build.py (load_rubrics), rusca package / rusca_scaffold_agent / rusca_agent_loop.yaml, T01_MATH_SCORER_LOCATIONS.md, ALGO_CODE_MAP.md (0 hits), t01_math_harness.py (참고자료/ex/t01_math_kit), t15_reward_v3.py, _overlong_fields, build/rl_validate_rubrics.py, build/math_fixture.py, SWE_EXEC_PATHS.md, synth_T01/src/, patched verl ray_trainer.py/agent_loop.py/constants_ppo.py, and the three original bundles.",
  "evidence": "sources/rl_code_v1/reward/t15_reward_dispatch.py:2,48; sources/t01_math_reward_rubric/README.md:72,105-108; sources/rl_code_v1/docs/REWARD_DESIGN.md:211,238; sources/rl_code_v1/docs/MATH_REWARD.md:4,109,125; sources/t01_math_reward_rubric/t01_math_reward.py:44,1103; sources/rl_code_v1/harness/t15_code_harness.py:2-4"
 }
]