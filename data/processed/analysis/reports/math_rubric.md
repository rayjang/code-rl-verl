# T01 math reward + rubric reference — analysis

Path aliases used below (all under `/scratch/r919a03/code_verl_test/sources/`):

- **B** = `t01_math_reward_rubric/t01_math_reward.py` (1,179 lines, 53,706 B, mtime 2026-08-28 17:59)
- **R** = `t01_math_reward_rubric/README.md` (147 lines)
- **J** = `t01_math_reward_rubric/rubrics/rubric_math.jsonl` (4,911 lines, 4,696,199 B)
- **V** = `rl_code_v1/reward/math/t01_math_reward.py` (268 lines, 10,560 B, mtime 2026-09-02 00:00:00)
- **M** = `rl_code_v1/docs/MATH_REWARD.md` (156 lines)

Scratch outputs written to `/scratch/r919a03/code_verl_test/data/processed/analysis/`: `rubric_stats.py` (rubric distribution script), `keys_check.py` (imports both modules, enumerates keys), `diff_rl_v1_vs_bundle.patch` (1,399-line unified diff). Both modules were imported and executed under Python 3.9.18 / sympy 1.14.0; `math_verify` and `antlr4` are NOT installed in this environment (affects the symbolic tier — see §1.6, §5).

---

## 1. The verl reward contract

### 1.1 Signatures

Both copies expose exactly the same two entry points:

```python
compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict
compute_score(data_source, solution_str, ground_truth, extra_info=None, **kw) -> float
```
- B:1134 and B:1173-1174 (`compute_score` returns `compute_score_dict(...)["score"]`); documented at B:29-30.
- V:231 and V:267-268; documented at V:15-16 and M:213-216.
- verl wiring: `custom_reward_function.path=.../t01_math_reward.py`, `custom_reward_function.name=compute_score_dict` (R:50-53, R:113-114); B:38 says `name=compute_score` and B:39 says the T15 dispatcher routes `data_source` starting with `t01_*` here (dispatcher header confirms `t01_* → T01_SCORER (수학)`, `rl_code_v1/reward/t15_reward_dispatch.py:5`).
- `ground_truth` must be the dataset's `gt` field, not `answer` (the full solution text) — passing `answer` makes every row wrong (R:35-36, B:34). B additionally accepts a list/tuple and takes element 0 (B:1137-1140).
- `extra_info` is read only for `valid_response_length` and `max_response_length` (B:1105-1106, V:237-238). The rubric is never read by the scorer (R:18-19, B:11-12, M:117-118).

### 1.2 The complete returned key set — 21 keys (B)

Enumerated by importing B and calling `compute_score_dict` (return order, B:1149-1171):

| # | key | meaning (source) |
|--:|---|---|
| 1 | `score` | `base + overlong_penalty` (B:1152) |
| 2 | `answer_match` | `float(base)`, pure 0/1 correctness (B:1153) |
| 3 | `score_before_overlong` | `float(base)` (B:1118, B:1154) |
| 4 | `overlong_penalty` | `-frac * OVERLONG_PENALTY` or 0.0 (B:1117) |
| 5 | `overlong_fraction` | `min(1, exceed/BUFFER)` or 0.0 (B:1116) |
| 6 | `overlong_active` | 1.0 iff `OVERLONG_BUFFER > 0` (B:1120) |
| 7 | `at_response_limit` | 1.0 iff `rl >= ml` (B:1112) |
| 8 | `resp_tokens` | `float(valid_response_length)` (B:1122) |
| 9 | `resp_limit` | `float(max_response_length or MAXRESP)` (B:1122) |
| 10 | `math_has_boxed` | any `\boxed` in response (B:1160) |
| 11 | `math_n_boxed` | count of boxed spans (B:1160, `count_boxed` B:361-363) |
| 12 | `math_pred_empty` | 1.0 if extraction returned "" (B:1161) |
| 13 | `math_truncated` | 1.0 iff at limit AND no pred — separates "unsolved" from "cut off" (B:1162-1163) |
| 14 | `math_extract_tier` | 0=boxed 1=Answer: 2=display math 3=none (B:1164; extractor order B:370-425, `TIER_NONE` B:427) |
| 15 | `math_match_tier` | index into the 11 equivalence tiers, 11 = no match (B:1165; `TIER_NOMATCH` B:1046). NB the inline comment "0=문자열 … 5=기호 6=불일치" at B:1165 is stale — the code registers 11 tiers, so symbolic=10 and no-match=11 (verified at runtime). |
| 16 | `math_gt_kind` | gold shape code 0..6 = INT/NUM/TUPLE/SET/REL/EXPR/OTHER (B:1083, B:1086-1100) |
| 17 | `math_sym_used` | 1.0 iff a symbolic backend was found (B:1167, `symbolic_backend` B:933-948) |
| 18 | `math_sym_error` | 1.0 iff the symbolic tier raised (B:1168) |
| 19 | `math_scorer_error` | 1.0 iff any tier raised (B:1169) |
| 20 | `math_pred_chars` | `len(pred)` (B:1170) |
| 21 | `math_resp_chars` | `len(resp)` (B:1170) |

All 21 values are `float` (runtime check: value types == {'float'}). `KEYS` is computed once at import by calling the scorer on a fixed probe input and sorting (B:1176-1179); this fixes the key set at import time.

V returns 15 keys instead (V:224-228 `_KEYS`, V:247-264): the same first 9, then `math_answer_format`, `math_pred_empty`, `math_gold_unparsed`, `math_sympy_available`, `math_latex_parser_available`, `math_equiv_path`. `math_equiv_path` is a **string** (`string`/`numeric`/`collection`/`sympy`/`no_match`/`empty`/`gold_unparsed`, V:194-220, M:72). `_KEYS` in V is defined but never referenced (only occurrence is its definition, V:224).

### 1.3 The 3 invariants and how they are enforced

The numbered list appears in the code-track docs: `rl_code_v1/docs/REWARD_DESIGN.md:227-231` and `rl_code_v1/reward/t15_code_reward.py:8-12`:
1. **Same key set on every row** (no conditional keys) — verl builds the metric arrays from the batch's first row's keys (`agent_loop.py:1080`, cited at B:1081-1082 and `t15_reward_dispatch.py:16-17`).
2. **Values are float/int only** (B:32, R:55 say "float·int만"; V:18 and `t15_code_reward.py:11` allow `float/int/str/bool`; `REWARD_DESIGN.md:230` says float/str) — None/NaN/inf/collections forbidden.
3. **Deterministic** — no randomness, clock, or load dependence.

How B enforces them:
- Inv.1: the return dict is a single literal with all 21 keys, always filled (B:1149-1171; "전 행 항상 반환, 해당 없으면 0.0" B:1159); `KEYS` computed at import (B:1176-1179).
- Inv.2: every value is wrapped in `float(...)` or a `1.0/0.0` literal (B:1152-1170). Only stdlib is imported at module level (B:41-42, imports at B:50, B:453, B:1072-1073).
- Inv.3: no wall-clock timeouts anywhere. Termination of the symbolic tier is guaranteed by the pure "shape guard" `sym_admissible` (B:883-903: length ≤200, ≤8 heavy ops, brace depth ≤8, no exponent towers / exponents >1000 (B:852-867), ≤40 +/- terms, no ≥15-digit numbers, ≤4 functions, whitelisted chars/commands B:821-834, balanced brackets, no case-collision B:869-873). If the installed `math_verify` accepts `parsing_timeout`/`timeout_seconds`, they are explicitly set to `None` (B:989-998, B:1009, B:1019) because wall-clock timeouts made "the same gold/pred pair correct in one sample and wrong in another" (B:1004-1008). The sympy fallback avoids `simplify` (may not terminate) and instead evaluates at 4 fixed rational probe points (B:811, B:1024-1043). Bounded loops everywhere (`for _ in range(3/4/6)` at B:125, B:134, B:387; `guard < 4096` at B:161). Exceptions inside a tier are caught and recorded rather than swallowed, and the tier is skipped (B:1054-1064, B:1126-1132). Runtime check: two identical calls returned equal dicts.
- Externally, the kit harness checks: identical key set across rows, required 3 keys, no None/NaN/non-allowed types, `answer_match ∈ {0,1}`, correct > incorrect separation, determinism (M:6-17 shows the pass log for V on a 31-row fixture; the code-track harness has the same checks at `rl_code_v1/harness/t15_code_harness.py:95-109`). Self-test counts for B: normalize 61 · extract 24 · equal 93 (R:64, B:45); soak 500k+ calls with 0 contract violations / 0 hangs / 0 non-determinism (R:66).

V's enforcement is weaker: length cap `T01_SYMPY_MAX_LEN=200` instead of timeouts (V:47-49, M:80-82), `sympy.simplify` is used (V:181, may not terminate), and one value is a str.

### 1.4 `answer_match` semantics

- Pure 0/1 correctness, **no format signal mixed in** (B:4-8, B:1150-1153, R:56-57). Reason: DDCA uses this value to build the "correct-answer cluster" for length control (`ray_trainer.py:315` cited at B:1151); mixing format would split rollouts with the same answer into different clusters (B:6-8). The code track applies the same rule with `resolved` (`t15_code_reward.py:14-17, 151-152`; `REWARD_DESIGN.md:221-225`).
- `base = 1.0 if ok else 0.0` where `ok` comes from `is_equivalent(extract_answer(resp), gold)` (B:1142-1144). V: V:233-235, V:249.
- Harness requires `answer_match ∈ {0,1}` (M:13).

### 1.5 `score_before_overlong`

= `float(base)`, i.e. identical to `answer_match` in the math scorer (B:1118, B:1154; V:250). It exists so that `score` can carry the overlong penalty while the pre-penalty value stays observable (B:10). `score = base + overlong_penalty` (B:1152; V:248).

### 1.6 Overlong penalty — env vars and formula

Env vars (identical in B:1077-1079, V:44-46, and `t15_code_reward.py:30-32`; example at `rl_code_v1/verl_example.sh:18-20`):

| env | default | role |
|---|---|---|
| `T15_OVERLONG_BUFFER` | `0` (disabled) | penalty ramp length in tokens |
| `T15_OVERLONG_PENALTY` | `1.0` | maximum penalty magnitude |
| `T15_MAXRESP` | `15360` | fallback `max_response_length` |

B:1075-1076 explicitly says NOT to create new `T01_*` env vars because they do not propagate to Ray actors (only these three T15_* are propagated, per `constants_ppo.py:81~103`). Hence V's `T01_SYMPY_MAX_LEN` (V:49) was replaced by the hard-coded constants `SYM_MAX_LEN, SYM_MAX_OPS, SYM_MAX_DEPTH = 200, 8, 8` (B:813-814).

Formula (B:1102-1122, "same arithmetic as t15_reward_v3.py:543~601 and dispatcher `_overlong_fields`" B:1103; V:237-246 identical arithmetic):

```
rl = extra_info.valid_response_length ; ml = extra_info.max_response_length or MAXRESP
at_response_limit = 1 if rl >= ml else 0
if OVERLONG_BUFFER > 0:
    exceed = rl - (ml - OVERLONG_BUFFER)
    if exceed > 0:
        overlong_fraction = min(1.0, exceed / OVERLONG_BUFFER)
        overlong_penalty  = -overlong_fraction * OVERLONG_PENALTY
score = answer_match + overlong_penalty
```
So the penalty ramps linearly from 0 at `ml - BUFFER` to `-PENALTY` at `ml`. Difference: B raises `RuntimeError` if the buffer is on but length info is missing (B:1107-1109); V silently treats missing length as 0 (V:237).

### 1.7 Extraction and equivalence pipeline (for completeness)

- Normalization: 21 ordered steps `NORM_STEPS` (B:265-301, `normalize` B:303-309): unicode→LaTeX, markdown strip, `or/또는`→comma, wrapper strip, spacing macros, `\text{unit}` strip, prose-clause strip, `\text` unwrap, frac/binom name unify, brace args, brace scripts, degree strip, `$`/`%` strip, `\{`→`{`, whitespace collapse, infinity unify, thousands separator, leading relop strip, chain inequality→interval, trailing punct.
- Extraction: 3 extractors in priority order — last `\boxed{}` (with hedge detection `\boxed{A} or \boxed{B}` → joined list, B:379-386; innermost nested box B:387-395), `Answer:/정답:` line (B:402-414), last `$$..$$`/`\[..\]` (B:416-425). Deliberately no loose "last number" fallback (B:431). R:59 / B:16.
- Equivalence: 11 tiers in registration order `string, yesno, numeric, pm, structured, relation, arrow, gloss, textcase, annotation, symbolic` (runtime `TIER_NAMES`; docstring B:19-20 lists textcase before gloss — code order differs). First tier returning non-None wins (B:1054-1063). `numeric` uses exact `Fraction` arithmetic (B:542-553, B:570-574). Anti-reward-hacking guards: `1=2=3=4` chains rejected when they contain ≥2 distinct numerics (B:730-737); closed vs open interval brackets must match (B:618-621); closed numeric equations never sent to backend because `1=1` would match `9=0` (B:973-977); parse truncation detected by comparing free symbols (B:917-931, B:1013-1018).
- Backend preference: `math_verify` then `sympy.parsing.latex` (B:933-948). Environment caveat observed here: the probe only tests importability; with sympy present but antlr4 absent, backend = `sympy_latex` is reported (`math_sym_used=1`) yet every `parse_latex` call throws → tier returns None → `\boxed{x+1}` vs `1+x` scores 0.0 in B, while V scores 1.0 via its separate `sympify` path (V:29-42, V:179-180). V's probe calls `parse_latex(r"\frac{1}{2}")` at import to detect the antlr gap (V:36-42, M:59-64).

---

## 2. Rubric JSONL schema (`J`)

### 2.1 Fields and tags

Every line is a JSON object with exactly two top-level keys (4,911/4,911 rows):

```
index      str  "kd::<24 hex>"  (28 chars, all rows; prefix "kd" 4,911/4,911); unique per row (4,911 distinct)
criteria   list of exactly 3 objects, each with:
  criterion      str   the scaffold sentence injected into the prompt (ko or en)
  points         float 2.0 or 3.0
  tags
    judge          null   (all 14,733)
    inject         true   (all 14,733)  — bool
    scaffold_rank  int    1 or 2
    scaffold_kind  str    one of 7 math categories
    verify         str    one of strategy | subgoal | key_condition
    reward         false  (all 14,733)  — bool
```
Example row: R:75-82; first line of J. All 4,911 lines parse as JSON (0 bad lines). Field types are uniform (judge NoneType, inject bool, scaffold_rank int, scaffold_kind str, verify str, reward bool, points float — 14,733 each).

Semantics as documented in these files (the loader is not present — see §3): `index` is the join key and must equal the data row's `uid` (R:84-91); `criteria` is the list the builder attaches as `extra_info.rubrics` (R:98); `reward:false` + `judge:null` + `inject:true` mean the criteria are prompt-only scaffolds, never scored (R:18-19). What `scaffold_rank`, `verify`, and `points` do at runtime is only inferable from M:121-122 (rank = drop order) — UNKNOWN beyond that.

### 2.2 Value distributions (all 4,911 rows / 14,733 criteria)

| field | distribution |
|---|---|
| criteria per row | 3: 4,911 (100%) |
| `scaffold_kind` (criteria) | calculus 4,941 · algebra 2,328 · geometry 2,160 · combinatorics 2,013 · logic_other 1,131 · number_theory 1,128 · probability_stats 1,032 |
| `scaffold_kind` (rows; 1 kind per row) | calculus 1,647 · algebra 776 · geometry 720 · combinatorics 671 · logic_other 377 · number_theory 376 · probability_stats 344 |
| `verify` | strategy 4,911 · subgoal 4,911 · key_condition 4,911 (each exactly once per row) |
| `scaffold_rank` | 1: 9,822 · 2: 4,911 — strategy→1, subgoal→1, key_condition→2 always |
| `points` | 2.0: 8,807 · 3.0: 5,926 — strategy=3.0 always; subgoal=2.0 always; key_condition=2.0 (3,896) or 3.0 (1,015: all combinatorics 671 + probability_stats 344) |
| total points/row | 7.0: 3,896 · 8.0: 1,015 |
| criteria order within row | (strategy, subgoal, key_condition) 3,896 · (strategy, key_condition, subgoal) 1,015 (combinatorics + probability_stats) |
| `reward` / `inject` / `judge` | false / true / null on all 14,733 |
| row language (Hangul in criterion) | ko 2,476 · en 2,435; no row mixes languages; order is not strictly alternating (first 12: en ko en ko en en en ko ko en ko ko) |
| kind × lang (criteria) | algebra en 1,077 / ko 1,251 · calculus 2,382 / 2,559 · combinatorics 1,005 / 1,008 · geometry 1,131 / 1,029 · logic_other 618 / 513 · number_theory 573 / 555 · probability_stats 519 / 513 |
| unique `criterion` strings | **42** = 7 kinds × 3 verify × 2 languages — the rubric is category-level templates, not per-problem hints (matches R:73 "7 categories × ko/en, 3 criteria per item" and R:124 "7카테고리 일반 지침") |

R:30 says the ko/en data files have identical uid order; the rubric's ko/en split (2,476 vs 2,435) shows one rubric row per uid in whichever language, not both — UNKNOWN which side decides language (not in these files).

---

## 3. RUSCA semantics as documented in these files

The RuscaRL implementation (`rusca` package, `rusca_scaffold_agent`, `rusca_agent_loop.yaml`, `t15_multitask_build.py`, `load_rubrics()`, `build/rl_validate_rubrics.py`) is **not in the tree** (checked: `find` over all 47 files under `sources/`, `grep -rn` for rusca/load_rubrics/static_pack/scaffold_rank/lam/agent_loop returns only R, B, M and the dispatcher comment). Everything below is what R and M state; implementation details are UNKNOWN.

### 3.1 Scaffold injection into the prompt
- The rubric criteria are "scaffold phrases (prompt)", used **before** rollout, during the "first 22% of training only" (R:14-15). The reward function is rule-based from start to finish; the scaffold only affects rollout generation and does not enter the advantage (R:18-19, M:116-118, B:11-12).
- The agent loop `rusca_scaffold_agent` does the injection; the reward file never sees the rubric (R:107, R:18).
- How the criteria text is rendered into the prompt (template, position, language handling): UNKNOWN.

### 3.2 Decay schedule (`lam`)
Only a table exists, for the **code** profile validation (M:127-135), quoted verbatim:

```
검사 6,518행  프로파일=code       스키마 위반: 0건
   step  lam(i=0)   주입 기준수(variant별)
      0    1.0000   6 6 6 5 6 5
     10    0.5000   3 3 3 3 3 3
     12    0.0067   0 0 0 0 0 0     ← 24% 지점에서 비계 완전 제거
     50    0.0000   0 0 0 0 0 0
  학습 종료 시 주입 0 (rule-only 전환): True
```
- No formula is given anywhere in these files: **UNKNOWN**. What `i` in `lam(i=0)` indexes is UNKNOWN (grep for `lam` finds only M:129). Numerical observation only (inference, not from the files): the four points are consistent with a logistic in step with midpoint at step 10 (=0.2·50) and steepness ≈2.5/step (0.0067 ≈ e⁻⁵), but this is a fit, not documentation.
- `total_steps` is passed as `+actor_rollout_ref.rollout.custom.rusca.total_steps=$STEPS` (R:111), so the schedule is presumably a function of `step/total_steps` — UNKNOWN.
- Two different percentages are quoted for the scaffold-off point: "first 22%" (R:15) vs "24% point" (M:132, step 12 of 50). Not reconciled in the files.

### 3.3 Drop-rank ordering per profile
- **MATH profile** (`rubric_profile="math"`, M:120-122): drop order `answer_hint`/`step_hint` (rank 0) → `strategy`/`subgoal` (1) → `key_condition` (2) → `show_work`/`self_check` (3) → `answer_format`/`no_skip` (4). The delivered J uses only ranks 1 and 2 with exactly the verify names strategy/subgoal/key_condition (§2.2), consistent with this table; rank-0 and rank-3/4 verify kinds never appear in J.
- **code profile**: M:124 says "the same structure applied to the code track" but lists no rank table. However the code-track data in `rl_code_v1` embeds it (`extra_info.rubrics` in `rl_code_v1/sample.jsonl` and all three parquets, tabulated at runtime; `rubric_profile="code"` on all 6,516 + 162 + 16,464 rows):

| rank | verify | points | where |
|--:|---|--:|---|
| 0 | `failing_test` (swe) / `impl_hint` (unittest) | 2.0 | instance-specific: names the failing tests / required symbol names |
| 1 | `approach` | 1.5 | all rows |
| 2 | `edge_cases`, `complexity` | 1.5 | all / most rows |
| 3 | `tests_pass` | 1.0 | swe rows only (735 core_train) |
| 4 | `output_format`, `no_extra` | 1.0, 0.5 | all rows |

`scaffold_kind` is always `"hint"`, `judge` is `false` (bool, not null as in math), `inject` true, `reward` false; 5 or 6 criteria per row; variants `ut_function/ut_pytest/ut_stdio/swe_32k/swe_64k/swe_128k`. Whether the "drop order" semantic (rank 0 dropped first) is the same as MATH is asserted only by M:124 ("same structure") — the rank→drop mapping for code is otherwise UNKNOWN.

### 3.4 Variant-level injection counts
M:130-133: at step 0 the six validated variants inject `6 6 6 5 6 5` criteria (matches 5-or-6 criteria per code row: rows with `failing_test`+`tests_pass` or `impl_hint` have 6, others 5); at step 10 (lam=0.5) each injects 3; at step 12 and 50 none. Which variants the six columns are is UNKNOWN (sample.jsonl has 6 rows: 3× ut_function, swe_32k/64k/128k with counts 6,6,6,5,6,5 in some order — consistent but not proven). How `lam` maps to "how many criteria to keep" (top-k by rank? per-criterion probability?) is UNKNOWN.

### 3.5 Rule-only transition point
"Injected criteria = 0 at end of training (rule-only transition): True" (M:134); complete removal at step 12/50 = 24% (M:132); R:15 says 22%. Since the reward is rule-based throughout, "rule-only" refers only to the prompt losing its scaffold (M:116-118).

### 3.6 Agent loop and config keys (R:104-120)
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
- `calculate_log_probs=False` rationale (R:117-118): the rollout log-probs are conditioned on the scaffolded prompt; using them as "old" log-probs makes the importance ratio mismatch (the trainer must recompute log-probs on the un-scaffolded prompt). Do not combine with `True`.
- `static_pack`: do not set it (R:119-120) — every row has a rubric so no fallback is needed, and setting it would silently mask missing data. What `static_pack` actually is (a fixed rubric pack used when a row has none, by the name and description): UNKNOWN beyond R:119-120.
- Contents of `rusca_agent_loop.yaml` and the agent loop code: UNKNOWN.

### 3.7 `load_rubrics()` and the builder contract (R:70-100)
- J is "exactly the `load_rubrics()` spec of T15 `t15_multitask_build.py`" and was verified to load with that function (R:72). `load_rubrics(path)` returns a mapping `index → criteria` (R:97).
- Builder attaches, per data row: `ei["index"] = row["uid"]` (R:89); `ei["rubrics"] = rub.get(row["uid"])` as a `list[RUBRIC_TYPE]`, **not a JSON string** (R:98); `ei["rubric_profile"] = "math"` (R:99). `RUB = {"math": ".../rubrics/rubric_math.jsonl"}` (R:96).
- The T15 builder raises immediately if `extra_info.index` has no rubric — it does not skip silently (R:86-87). J covers 100% of the 4,911 uids (0 orphan indices, R:91).
- Code-track evidence that the same contract is in use: every rl_code_v1 record has `extra_info.index == extra_info.instance_id` (6,516/6,516 core_train; 162/162 val; 16,464/16,464 ext), `rubrics` stored as a list, `rubric_profile="code"`.
- `RUBRIC_TYPE` definition and `load_rubrics` code: UNKNOWN.

---

## 4. Measured effect of the rubrics (R:122-136)

Quoted numbers (R:126-130):

| condition | exploration-open rate |
|---|---|
| baseline (re-sample without scaffold) | 10.7% |
| category rubric (this J) | 10.9% (z = +0.06) |
| per-problem hints | 16.4% (4B) · 32.3% (14B; accuracy 27.3% → 37.4%) |

- The metric: rows with `p0 == 0` mean "0 of 8 samples correct", not probability 0, so re-sampling alone "opens" 10.7%; the category rubric did not exceed this base rate (R:132-133). Three variants (procedural instruction / conditional / tool menu) all gave the same null result (R:133).
- What worked was per-problem hints, but 3,674 distinct hints are not human-maintainable and must be regenerated per dataset; if switched, only the `index`/`criteria` format needs to be preserved (R:135-136). Sample sizes, models, and step counts behind these numbers: UNKNOWN (not in files beyond "4B"/"14B").

---

## 5. Differences between the two `t01_math_reward.py` copies

`diff -u V B` = 1,399 lines: 203 lines removed, 1,028 added, only 51 context lines in common; only 4 `def` names are shared (`compute_score`, `compute_score_dict`, `extract_answer`, `is_equivalent`), md5 `4796520b…` (V) vs `db91a5e0…` (B). Effectively a rewrite, not an edit. Structural differences:

| aspect | V (rl_code_v1) | B (bundle) |
|---|---|---|
| size | 268 lines | 1,179 lines, `__version__ = "reward-v1"` (B:1071), "generated from synth_T01/src, edit the modules not this file" (B:44-45) |
| keys | 15, one is `str` (`math_equiv_path`, V:263); contract says float/int/str/bool (V:18) | 21, all float (B:32, B:1149-1171) |
| normalization | single `_normalize` (V:100-119), 13-ish ad-hoc substitutions | 21 named ordered steps with `skip=` for ablation (B:265-309) |
| extraction | last balanced `\boxed`, `Answer:/정답:` line, GSM8K `####` (V:78-90) | boxed (+`\fbox`/`\framebox`, brace-less `\boxed 42`, hedge join, innermost nested), answer line with prefix re-strip, last display math; **no `####`** (B:327-445) |
| equivalence | 5 stages: string, numeric (float, rel tol 1e-6), collection, sympy (`parse_latex` then `sympify`, `simplify(a-b)`), no_match (V:191-220) | 11 tiers with exact `Fraction` numeric, yes/no, `\pm`, structured with bracket-type checks, relation/label logic, arrow, gloss, textcase, annotation, symbolic (B:501-1043) |
| symbolic backend | sympy required-optional, probes antlr by calling `parse_latex` at import (V:36-42) | `math_verify` preferred, else `sympy_latex`; import-only probe (B:933-948); wall-clock timeouts disabled (B:989-1019); truncation/free-symbol guards |
| determinism guard | `T01_SYMPY_MAX_LEN` env (V:49) | hard-coded shape guards, no new env vars because they don't reach Ray actors (B:1075-1079, B:813-814) |
| overlong | silent 0 if length missing (V:237) | `RuntimeError` if buffer on and length missing (B:1107-1109) |
| ground_truth | `str()` passthrough | list/tuple → element 0 (B:1137-1140) |
| error handling | exceptions swallowed inside `_sympy_equal` (V:186-187) | per-tier exception recorded, warned once to stderr, surfaced via `math_scorer_error`/`math_sym_error` (B:1054-1064, B:1126-1132) |
| observed behavior here | `\boxed{3} or \boxed{4}` vs gold `4` → **1.0** (last boxed) | → **0.0** (hedge joined to `3, 4`, structured tier) |
| | `\boxed{x+1}` vs `1+x` → 1.0 (sympify path) | → 0.0 in this env (antlr4 missing; would be handled by `math_verify` if installed) |

**Which is newer:** by content lineage, **B is the newer, evolved version** and V is the earlier minimal stub-fill:
- V describes itself as filling the kit stub's two TODO functions (V:2-12) and M is titled "email (1)" and says math RL data could not yet be built (M:139-147); `rl_code_v1/HANDOFF.md:241` lists MATH_REWARD.md as "out of scope — reference only".
- B references later artefacts: rollout validation rounds "8R", "9R" (B:379-381, B:959-961), 20k/88K full-set measurements (B:25, B:219, B:277), DDCA/`ray_trainer.py:315` (B:1151), `t15_reward_v3.py` (B:1103), a 500k-call soak and 10 rounds × 3 models (R:64-67), and the bundle README is a handoff ("인계본", R:8) with a completed 4,911-row rubric.
- Filesystem mtimes point the other way (V 2026-09-02 00:00:00 vs B 2026-08-28 17:59:02), but every file under `rl_code_v1/` carries the identical `2026-09-02 00:00:00` stamp, which indicates a normalized packaging timestamp rather than an edit time. Treat this ordering as an inference from content, not a proven fact.

---

## 6. What transfers to a coding verifier

### 6.1 Reuse as-is
- **Contract shape**: `compute_score_dict/compute_score` signatures, the three required keys `score`/`answer_match`/`score_before_overlong`, fixed key set computed at import, all-float values, no conditional keys, overlong block with `T15_OVERLONG_BUFFER`/`T15_OVERLONG_PENALTY`/`T15_MAXRESP` and the identical formula. `rl_code_v1/reward/t15_code_reward.py:40-50, 86-102, 105-153` already implements exactly this (24 keys, `_KEYS` template, `_clean`, same `_overlong`).
- **`answer_match` = binary resolved only**, never partial credit (B:6-8; `t15_code_reward.py:151-152`; `REWARD_DESIGN.md:221-225`). Partial credit belongs in `score`/`score_before_overlong`, as the code ladder already does (`REWARD_DESIGN.md:8-18`).
- **Fail-loud philosophy**: raise on missing wiring instead of silently scoring 0 (B:1107-1109; `t15_code_reward.py:67-71`; `t15_reward_dispatch.py:123-127`), and expose failure causes as observability keys (`math_scorer_error`, `math_truncated` ↔ `err_kind`, `infra_excluded`, `fmt_*`).
- **Rubric JSONL schema**: `{"index", "criteria":[{"criterion","points","tags":{judge,inject,scaffold_rank,scaffold_kind,verify,reward}}]}` with `index == extra_info.index == instance_id`, `rubrics` attached as a list, `rubric_profile` set, no `static_pack`. The code-track parquets already conform (§3.7), so the loader/builder contract is the same.
- **Determinism discipline**: no wall-clock-dependent decisions in the *scoring logic*; bounded loops; memoization keyed on inputs only.

### 6.2 What must change
- **Verify vocabulary and rank table**: math's `strategy/subgoal/key_condition` (ranks 1-2, points 2-3) do not apply. The code profile in the data uses `failing_test/impl_hint` (0) → `approach` (1) → `edge_cases/complexity` (2) → `tests_pass` (3) → `output_format/no_extra` (4), points 0.5-2.0, `scaffold_kind="hint"`, `judge=false` (bool). Any new code rubrics must match that profile's expectations, which live in the missing `rusca` code — UNKNOWN whether unknown `verify` values are rejected.
- **Rank-0 instance-specific hints are the only kind shown to help** (R:129, R:135): the math result says category templates are indistinguishable from baseline; the code rubrics already carry per-instance `failing_test`/`impl_hint` at rank 0, which is the analogue of the "per-problem hint" that worked. Any measurement of rubric effect for code should separate rank-0 (instance) from rank ≥1 (template) criteria.
- **Extraction/equivalence tiers are not transferable**; their code-side counterparts are the 6-stage patch extraction cascade (`REWARD_DESIGN.md:35-63`) and execution-based judging. The one transferable idea is the *hedge* guard (B:379-386: two boxed answers joined by "or" are treated as a list, not the last one) ↔ "pick the last diff, not the longest" (`REWARD_DESIGN.md:50-51`).
- **Invariant 3 (determinism) cannot be satisfied the same way**: math forbids timeouts and bounds work by input shape (B:883-903); test execution inherently has timeouts and flakiness. rl_code_v1 handles this by classifying infra failures as `infra_*` with `infra_excluded=1` rather than 0 (`t15_code_reward.py:34-36, 126-128, 143`) and relaxing the harness determinism check to "1 of 2 runs agree" (`t15_code_harness.py:5, 103-109`). A coding verifier must keep this classification so timeouts do not masquerade as wrong answers (`REWARD_DESIGN.md:109-112`).
- **String-valued keys**: B's contract says float/int only (B:32, R:55) while the code reward emits `err_kind`, `patch_fmt`, `track` strings (`t15_code_reward.py:47`) and the dispatcher tolerates `int/float/str` (`t15_reward_dispatch.py:109`). If the two scorers share a batch through the dispatcher, key-set union at import is mandatory (`t15_reward_dispatch.py:15-21, 79-84`); a code verifier should either encode categorical values as ints (as B does with `math_gt_kind`, `math_extract_tier`, B:1081-1083) or keep them behind the dispatcher's `_coerce`.
- **Reward-hacking surface differs**: math guards against answer hedging and equation chains (B:379-386, B:730-737, B:973-977); code needs test-file-edit blocking and the always-true `__eq__` canary (`REWARD_DESIGN.md:114-118, 162-204`).
- **`calculate_log_probs=False` and the scaffold decay** apply unchanged if RUSCA is used for code (M:124-135 reports it was validated on the code profile), but the decay formula, `lam`'s definition, and what "22% vs 24%" means remain UNKNOWN until the `rusca` package / `rl_validate_rubrics.py` are obtained.

### 6.3 UNKNOWN list (where looked)
- `lam` formula, meaning of `i`, per-variant injection rule: only M:127-135; no code in tree.
- `load_rubrics()`, `RUBRIC_TYPE`, `static_pack`, `rusca_agent_loop.yaml`, `rusca_scaffold_agent` implementation: referenced at R:72, R:96-99, R:105-120; absent from all 47 files.
- Code-profile drop-rank semantics: M:124 only; rank table inferred from data tags (`rl_code_v1/sample.jsonl`, parquets).
- How ko/en rubric language is chosen per uid: R:30, R:73 only.
- Experimental setup behind the 10.7%/10.9%/16.4%/32.3% numbers: R:126-133 only.
- `t01_math_harness.py` (kit) and `T01_MATH_SCORER_LOCATIONS.md`: referenced at M:4, M:109, `REWARD_DESIGN.md:211`; not in tree.

## key_facts
[
 {
  "claim": "Both copies expose compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict and compute_score(...) -> float",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1134,1173-1174; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:231,267-268"
 },
 {
  "claim": "Bundle scorer returns exactly 21 float keys: score, answer_match, score_before_overlong, overlong_penalty, overlong_fraction, overlong_active, at_response_limit, resp_tokens, resp_limit, math_has_boxed, math_n_boxed, math_pred_empty, math_truncated, math_extract_tier, math_match_tier, math_gt_kind, math_sym_used, math_sym_error, math_scorer_error, math_pred_chars, math_resp_chars (verified by import)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1149-1171,1177-1179"
 },
 {
  "claim": "rl_code_v1 copy returns 15 keys including a string-valued math_equiv_path; its _KEYS tuple is never used",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:224-228,247-264"
 },
 {
  "claim": "Three contract invariants: same key set every row, float/int values only, deterministic; the 'invariant 3' cited in the math files is determinism",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:8-12; /scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/REWARD_DESIGN.md:227-231; /scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:22-25,32,452"
 },
 {
  "claim": "Determinism is enforced by refusing wall-clock timeouts (math_verify parsing_timeout/timeout_seconds forced to None) and bounding symbolic work with the pure shape guard sym_admissible",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:883-903,989-998,1004-1019"
 },
 {
  "claim": "answer_match is pure 0/1 correctness with no format signal because DDCA uses it to build correct-answer clusters (ray_trainer.py:315)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:4-8,1150-1153; /scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:56-57"
 },
 {
  "claim": "score_before_overlong equals answer_match (float(base)); score = base + overlong_penalty",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1118,1152-1154"
 },
 {
  "claim": "Overlong env vars T15_OVERLONG_BUFFER (default 0 = off), T15_OVERLONG_PENALTY (1.0), T15_MAXRESP (15360); penalty = -min(1, (rl-(ml-BUFFER))/BUFFER) * PENALTY when exceed > 0",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1077-1079,1102-1122; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:44-46,237-246"
 },
 {
  "claim": "New T01_* env vars are deliberately not created because only the three T15_* vars propagate to Ray actors",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1075-1076"
 },
 {
  "claim": "Bundle _overlong raises RuntimeError when buffer>0 and length info is missing; rl_code_v1 silently treats it as 0",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1107-1109; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:237"
 },
 {
  "claim": "Extraction has 3 extractors (boxed, answer_line, display_math) and equivalence has 11 tiers in code order string,yesno,numeric,pm,structured,relation,arrow,gloss,textcase,annotation,symbolic; TIER_NONE=3, TIER_NOMATCH=11",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:370-427,501-1046"
 },
 {
  "claim": "The inline comment for math_match_tier ('0=문자열 … 5=기호 6=불일치') is stale relative to the 11 registered tiers",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1165"
 },
 {
  "claim": "Rubric JSONL: 4,911 rows, each {index:'kd::<24hex>', criteria:[3 items]}; every criterion has criterion/points/tags{judge:null, inject:true, scaffold_rank, scaffold_kind, verify, reward:false}",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/rubrics/rubric_math.jsonl:1; /scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:75-82"
 },
 {
  "claim": "Rubric distributions: scaffold_kind calculus 4941/algebra 2328/geometry 2160/combinatorics 2013/logic_other 1131/number_theory 1128/probability_stats 1032 criteria; verify strategy/subgoal/key_condition 4911 each; scaffold_rank 1:9822, 2:4911; points 2.0:8807, 3.0:5926; reward false and inject true on all 14733; rows ko 2476 / en 2435; only 42 unique criterion strings",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/rubric_stats.py output over /scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/rubrics/rubric_math.jsonl"
 },
 {
  "claim": "index must equal the data row uid; the T15 builder raises immediately if extra_info.index has no rubric; rubric covers 100% of 4,911 uids",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:84-91"
 },
 {
  "claim": "Builder contract: ei['index']=row['uid']; ei['rubrics']=load_rubrics(path).get(uid) as list (not JSON string); ei['rubric_profile']='math'",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:89,96-99"
 },
 {
  "claim": "Launch config keys: default_agent_loop=rusca_scaffold_agent, agent_loop_config_path=rusca_agent_loop.yaml, +rollout.custom.rusca.enable/profile/total_steps, calculate_log_probs=False; static_pack must not be set",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:104-120"
 },
 {
  "claim": "calculate_log_probs=True is forbidden because rollout log-probs are conditioned on the scaffolded prompt and would corrupt the importance ratio as 'old' log-probs",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:117-118"
 },
 {
  "claim": "MATH profile drop-rank order: answer_hint/step_hint(0) -> strategy/subgoal(1) -> key_condition(2) -> show_work/self_check(3) -> answer_format/no_skip(4)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/MATH_REWARD.md:120-122"
 },
 {
  "claim": "Decay table (code profile validation, 6,518 rows): step 0 lam=1.0 inject 6 6 6 5 6 5; step 10 lam=0.5 inject 3 each; step 12 lam=0.0067 inject 0 (24% point); step 50 lam=0; rule-only at end True. No formula given anywhere",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/MATH_REWARD.md:127-135"
 },
 {
  "claim": "README says scaffold is used only in the first 22% of training, while MATH_REWARD.md says complete removal at the 24% point — not reconciled",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:15; /scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/MATH_REWARD.md:132"
 },
 {
  "claim": "Code-profile rubric tags found in the data: verify failing_test/impl_hint rank 0 (2.0), approach rank 1 (1.5), edge_cases/complexity rank 2 (1.5), tests_pass rank 3 (1.0), output_format/no_extra rank 4 (1.0/0.5); scaffold_kind 'hint'; judge false; rubric_profile 'code'; index==instance_id on all rows",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/sample.jsonl:1 (extra_info.rubrics); /scratch/r919a03/code_verl_test/sources/rl_code_v1/data/parquet/t15_code_rl_core_train.parquet (6,516 rows, tabulated at runtime)"
 },
 {
  "claim": "Measured rubric effect: baseline re-sample opens 10.7%, category rubric 10.9% (z=+0.06), per-problem hints 16.4% (4B) and 32.3% (14B, accuracy 27.3%->37.4%); category rubric indistinguishable from baseline across 3 variants",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/README.md:124-136"
 },
 {
  "claim": "The RUSCA implementation (rusca package, rusca_scaffold_agent, rusca_agent_loop.yaml, t15_multitask_build.py/load_rubrics, rl_validate_rubrics.py) is absent from the tree; grep over all 47 files finds only references in README.md, MATH_REWARD.md, and the reward file comments",
  "evidence": "find/grep over /scratch/r919a03/code_verl_test/sources (47 files); hits only at t01_math_reward_rubric/README.md:72,96-120 and rl_code_v1/docs/MATH_REWARD.md:114-135"
 },
 {
  "claim": "diff of the two copies: 1,399-line unified diff, 203 removed / 1,028 added, only 4 shared def names; effectively a rewrite",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/diff_rl_v1_vs_bundle.patch"
 },
 {
  "claim": "Bundle copy is the newer version by content (version tag reward-v1, generated from synth_T01/src, references validation rounds 8R/9R, 20k/88K full-set runs, DDCA); rl_code_v1 copy is the earlier stub-fill and MATH_REWARD.md states math data was not yet built; rl_code_v1 mtimes are uniformly normalized to 2026-09-02 00:00:00 so mtime is not informative",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:44-45,379-381,959-961,1071,1151; /scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/MATH_REWARD.md:139-147; /scratch/r919a03/code_verl_test/sources/rl_code_v1/HANDOFF.md:241"
 },
 {
  "claim": "Observed behavioral difference: '\\boxed{3} or \\boxed{4}' vs gold '4' scores 1.0 in rl_code_v1 (last boxed) but 0.0 in bundle (hedge joined into a list)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:379-386; keys_check.py runtime output"
 },
 {
  "claim": "In this environment (no math_verify, no antlr4) the bundle reports backend sympy_latex but parse_latex throws, so '\\boxed{x+1}' vs '1+x' scores 0.0 in bundle and 1.0 in rl_code_v1 via its separate sympify path",
  "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:933-948,1024-1027; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:29-42,179-180"
 },
 {
  "claim": "The code reward already implements the same contract (24-key _KEYS template, _clean type coercion, identical _overlong formula, answer_match = resolved only)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:40-50,74-102,151-153"
 },
 {
  "claim": "Code track relaxes determinism (harness accepts 1 of 2 runs agreeing) and classifies timeouts/sif absence as infra_* with infra_excluded=1 rather than scoring 0",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:5,103-109; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:34-36,126-128,143"
 },
 {
  "claim": "Dispatcher builds the union key template at import time because verl builds metric arrays from the first row's keys (agent_loop.py:1080); it coerces None/NaN/non-scalar values and permits int/float/str",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_reward_dispatch.py:15-21,79-84,94-113"
 }
]