{
 "corrections": [
  {
   "claim": "Both copies expose compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw) -> dict and compute_score(...) -> float",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "/scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:1134 `def compute_score_dict(data_source, solution_str, ground_truth, extra_info=None, **kw):`, :1173-1174 compute_score returns [\"score\"]; /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/math/t01_math_reward.py:231, :267-268 identical signatures. Both imported and called successfully at runtime."
  },
  {
   "claim": "Bundle scorer returns exactly 21 float keys: score, answer_match, score_before_overlong, overlong_penalty, overlong_fraction, overlong_active, at_response_limit, resp_tokens, resp_limit, math_has_boxed, math_n_boxed, math_pred_empty, math_truncated, math_extract_tier, math_match_tier, math_gt_kind, math_sym_used, math_sym_error, math_scorer_error, math_pred_chars, math_resp_chars (verified by import)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "Runtime import of t01_math_reward_rubric/t01_math_reward.py: len(dict)=21, key order exactly as listed, value types == {'float'}, len(KEYS)=21. Source: return literal at :1149-1171; KEYS at :1177-1179."
  },
  {
   "claim": "rl_code_v1 copy returns 15 keys including a string-valued math_equiv_path; its _KEYS tuple is never used",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "rl_code_v1/reward/math/t01_math_reward.py:224-228 defines _KEYS (15 names); :247-264 returns 15 keys, :263 `\"math_equiv_path\": path` (str). `grep -n _KEYS` hits only line 224. Runtime: 15 keys, only non-float value is math_equiv_path (str); returned key order == _KEYS."
  },
  {
   "claim": "Three contract invariants: same key set every row, float/int values only, deterministic; the 'invariant 3' cited in the math files is determinism",
   "verdict": "confirmed",
   "correction": "Structure confirmed, but the allowed type set differs by source: 'float·int만' is the bundle/README wording (B:32, README:55); the cited code-track evidence says float/int/str/bool (t15_code_reward.py:11) and float/str (REWARD_DESIGN.md:230); V:18 says float|int|str|bool.",
   "evidence": "rl_code_v1/reward/t15_code_reward.py:8-12 (계약 3불변식: 1 same keys, 2 types, 3 결정적); rl_code_v1/docs/REWARD_DESIGN.md:227-231; bundle :24 '(계약 불변식 3)' after the no-clock-timeout sentence, :452 '결정성(계약 불변식 3)'; V:48 '결정성을 깨지 않는다(계약 불변식 3)'."
  },
  {
   "claim": "Determinism is enforced by refusing wall-clock timeouts (math_verify parsing_timeout/timeout_seconds forced to None) and bounding symbolic work with the pure shape guard sym_admissible",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :883-903 sym_admissible (len<=200 via SYM_MAX_LEN :813, heavy ops<=8, depth<=8, _bad_exponent, terms<=40, no 15+-digit numbers, funcs<=4, safe chars, balanced brackets, whitelist cmds, no case collision); :989-998 mv_timeout_kw returns {name: None} if the parameter exists; :1009 parsing_timeout, :1019 timeout_seconds; :1004-1008 rationale. Runtime: two identical calls returned equal dicts."
  },
  {
   "claim": "answer_match is pure 0/1 correctness with no format signal because DDCA uses it to build correct-answer clusters (ray_trainer.py:315)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :6-8 (answer_match 는 순수 정오답… DDCA가 이 값으로 정답 군집을 만들기 때문), :1150-1151 '(ray_trainer.py:315)', :1153 `\"answer_match\": float(base)`; README.md:56-57."
  },
  {
   "claim": "score_before_overlong equals answer_match (float(base)); score = base + overlong_penalty",
   "verdict": "confirmed",
   "correction": "Code confirmed; note the module docstring at bundle :4 says `score = answer_match × overlong_penalty` (multiplication), which contradicts the code's addition.",
   "evidence": "bundle :1118 `\"score_before_overlong\": float(base)`, :1152 `\"score\": float(base + ov[\"overlong_penalty\"])`, :1153-1154. Runtime with buffer=1024, rl=15000, ml=15360: score_before_overlong=1.0, penalty=-0.6484375, score=0.3515625."
  },
  {
   "claim": "Overlong env vars T15_OVERLONG_BUFFER (default 0 = off), T15_OVERLONG_PENALTY (1.0), T15_MAXRESP (15360); penalty = -min(1, (rl-(ml-BUFFER))/BUFFER) * PENALTY when exceed > 0",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :1077-1079 and V:44-46 identical `os.environ.get(\"T15_OVERLONG_BUFFER\",\"0\")`, `\"T15_OVERLONG_PENALTY\",\"1.0\"`, `\"T15_MAXRESP\",\"15360\"`; bundle :1113-1117 and V:241-245 exceed/frac/pen arithmetic. Runtime: expected -0.6484375 == B == V; at rl==ml penalty=-1.0, at_response_limit=1.0."
  },
  {
   "claim": "New T01_* env vars are deliberately not created because only the three T15_* vars propagate to Ray actors",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :1075-1076 '⚠ 새 T01_* env는 Ray 액터에 안 닿아 조용히 꺼지므로 만들지 않는다 (constants_ppo.py:81~103 전파 목록). 아래 셋은 이미 전파된다.' V:49 still reads T01_SYMPY_MAX_LEN."
  },
  {
   "claim": "Bundle _overlong raises RuntimeError when buffer>0 and length info is missing; rl_code_v1 silently treats it as 0",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :1107-1109 `if OVERLONG_BUFFER > 0 and (rl is None or not ml): raise RuntimeError(...)`; V:237 `rl = int(ei.get(\"valid_response_length\") or 0)`. Runtime with T15_OVERLONG_BUFFER=1024 and extra_info={}: B raised RuntimeError; V returned resp_tokens=0.0, penalty=0.0, score=1.0."
  },
  {
   "claim": "Extraction has 3 extractors (boxed, answer_line, display_math) and equivalence has 11 tiers in code order string,yesno,numeric,pm,structured,relation,arrow,gloss,textcase,annotation,symbolic; TIER_NONE=3, TIER_NOMATCH=11",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "@extractor at bundle :370 boxed, :402 answer_line, :416 display_math; :427 TIER_NONE=len(EXTRACTORS). @tier at :501 string, :560 yesno, :570 numeric, :584 pm, :595 structured, :713 relation, :748 arrow, :779 gloss, :790 textcase, :798 annotation, :953 symbolic; :1046 TIER_NOMATCH=len(EQ_TIERS). Runtime: extractor_names()==['boxed','answer_line','display_math'], TIER_NONE=3, tier_names() in that order, TIER_NOMATCH=11."
  },
  {
   "claim": "The inline comment for math_match_tier ('0=문자열 … 5=기호 6=불일치') is stale relative to the 11 registered tiers",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :1165 `\"math_match_tier\": float(mt_tier),        # 0=문자열 … 5=기호 6=불일치`; runtime symbolic index is 10 and no-match is 11 (e.g. `\\boxed{x+1}` vs `1+x` gave math_match_tier=11.0)."
  },
  {
   "claim": "Rubric JSONL: 4,911 rows, each {index:'kd::<24hex>', criteria:[3 items]}; every criterion has criterion/points/tags{judge:null, inject:true, scaffold_rank, scaffold_kind, verify, reward:false}",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "Independent recount of rubrics/rubric_math.jsonl: 4911 rows, 0 bad lines, top keys {criteria,index} on all, 3 criteria on all, 4911 unique index all matching ^kd::[0-9a-f]{24}$, 14733 criteria all with keys {criterion,points,tags}, tag keys {inject,judge,reward,scaffold_kind,scaffold_rank,verify}, judge NoneType on all, inject True on all, reward False on all. README.md:75-82 example matches line 1."
  },
  {
   "claim": "Rubric distributions: scaffold_kind calculus 4941/algebra 2328/geometry 2160/combinatorics 2013/logic_other 1131/number_theory 1128/probability_stats 1032 criteria; verify strategy/subgoal/key_condition 4911 each; scaffold_rank 1:9822, 2:4911; points 2.0:8807, 3.0:5926; reward false and inject true on all 14733; rows ko 2476 / en 2435; only 42 unique criterion strings",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "Independent recount: scaffold_kind calculus 4941, algebra 2328, geometry 2160, combinatorics 2013, logic_other 1131, number_theory 1128, probability_stats 1032; verify 4911 each; scaffold_rank {1:9822, 2:4911}; points {2.0:8807, 3.0:5926}; row language (Hangul test on criterion) ko 2476 / en 2435, 0 mixed rows; 42 unique criterion strings. Also strategy->rank1/3.0, subgoal->rank1/2.0, key_condition->rank2 with 3.0 only for combinatorics(671)+probability_stats(344)."
  },
  {
   "claim": "index must equal the data row uid; the T15 builder raises immediately if extra_info.index has no rubric; rubric covers 100% of 4,911 uids",
   "verdict": "confirmed",
   "correction": "Confirmed as README statements only; the 4,911-row data files (rl_5k_ko.jsonl/rl_5k_en.jsonl, README:16,28) are not in the tree (find for *rl_5k* returned nothing), so the 100% coverage / index==uid cannot be independently checked here.",
   "evidence": "README.md:84 '### ⚠ 딱 하나만 맞춰주면 된다 — index = uid', :86 'extra_info.index 로 루브릭을 붙이고, **없으면 즉시 예외**', :89 `ei[\"index\"] = row[\"uid\"]`, :91 '5K uid 4,911개를 100% 덮는다(고아 index 0개)'."
  },
  {
   "claim": "Builder contract: ei['index']=row['uid']; ei['rubrics']=load_rubrics(path).get(uid) as list (not JSON string); ei['rubric_profile']='math'",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "README.md:89 `ei[\"index\"] = row[\"uid\"]`; :96 `RUB = {\"math\": \".../rubrics/rubric_math.jsonl\"}`; :97 `rub = load_rubrics(RUB[\"math\"])  # index → criteria`; :98 `ei[\"rubrics\"] = rub.get(row[\"uid\"])  # list[RUBRIC_TYPE], JSON 문자열 아님`; :99 `ei[\"rubric_profile\"] = \"math\"`."
  },
  {
   "claim": "Launch config keys: default_agent_loop=rusca_scaffold_agent, agent_loop_config_path=rusca_agent_loop.yaml, +rollout.custom.rusca.enable/profile/total_steps, calculate_log_probs=False; static_pack must not be set",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "README.md:107 `actor_rollout_ref.rollout.agent.default_agent_loop=rusca_scaffold_agent`, :108 `agent_loop_config_path=.../rusca_agent_loop.yaml`, :109-111 `+actor_rollout_ref.rollout.custom.rusca.enable=True / profile=math / total_steps=$STEPS`, :112 `calculate_log_probs=False`, :119-120 '`static_pack` 은 지정하지 않는다'."
  },
  {
   "claim": "calculate_log_probs=True is forbidden because rollout log-probs are conditioned on the scaffolded prompt and would corrupt the importance ratio as 'old' log-probs",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "README.md:117-118 '⚠ `calculate_log_probs=True` 와 병용 금지 — rollout log-prob은 비계 조건 값이라 old로 쓰면 importance ratio가 어긋난다.'"
  },
  {
   "claim": "MATH profile drop-rank order: answer_hint/step_hint(0) -> strategy/subgoal(1) -> key_condition(2) -> show_work/self_check(3) -> answer_format/no_skip(4)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "rl_code_v1/docs/MATH_REWARD.md:120-122 '수학은 키트의 `MATH` 프로파일… 탈락 순위: `answer_hint`/`step_hint`(0) → `strategy`/`subgoal`(1) → `key_condition`(2) → `show_work`/`self_check`(3) → `answer_format`/`no_skip`(4).'"
  },
  {
   "claim": "Decay table (code profile validation, 6,518 rows): step 0 lam=1.0 inject 6 6 6 5 6 5; step 10 lam=0.5 inject 3 each; step 12 lam=0.0067 inject 0 (24% point); step 50 lam=0; rule-only at end True. No formula given anywhere",
   "verdict": "confirmed",
   "correction": "Table confirmed verbatim. Note: the '6,518행' figure does not match any shipped parquet (core_train 6,516; core_val 162; sum 6,678 = verl_example.sh:25).",
   "evidence": "MATH_REWARD.md:128 '검사 6,518행  프로파일=code', :130 '0 1.0000 6 6 6 5 6 5', :131 '10 0.5000 3 3 3 3 3 3', :132 '12 0.0067 0 0 0 0 0 0 ← 24% 지점에서 비계 완전 제거', :133 '50 0.0000', :134 '학습 종료 시 주입 0 (rule-only 전환): True'. `grep -rn '\\blam\\b' sources/` hits only MATH_REWARD.md:129."
  },
  {
   "claim": "README says scaffold is used only in the first 22% of training, while MATH_REWARD.md says complete removal at the 24% point — not reconciled",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "README.md:15 '롤아웃 **전**, 학습 초반 22%만'; MATH_REWARD.md:132 '← 24% 지점에서 비계 완전 제거'. No other file mentions either percentage."
  },
  {
   "claim": "Code-profile rubric tags found in the data: verify failing_test/impl_hint rank 0 (2.0), approach rank 1 (1.5), edge_cases/complexity rank 2 (1.5), tests_pass rank 3 (1.0), output_format/no_extra rank 4 (1.0/0.5); scaffold_kind 'hint'; judge false; rubric_profile 'code'; index==instance_id on all rows",
   "verdict": "refuted",
   "correction": "`complexity` carries 1.0 points, not 1.5 (only `edge_cases` is 1.5 at rank 2). Everything else in the claim is correct: failing_test/impl_hint rank 0 2.0; approach rank 1 1.5; edge_cases rank 2 1.5; tests_pass rank 3 1.0; output_format rank 4 1.0; no_extra rank 4 0.5; scaffold_kind 'hint'; judge False (bool); rubric_profile 'code'; index==instance_id on 6516/6516, 162/162, 16464/16464.",
   "evidence": "rl_code_v1/sample.jsonl rows 4-6 show `complexity rank 2 pts 1.0`; parquet tabulation core_train: ('complexity',2,1.0):5781, ('edge_cases',2,1.5):6516, ('failing_test',0,2.0):735, ('impl_hint',0,2.0):2089, ('approach',1,1.5):6516, ('tests_pass',3,1.0):735, ('output_format',4,1.0):6516, ('no_extra',4,0.5):6516; kinds {'hint':35404}; judge/inject/reward ('False',True,False) on all; rubric_profile 'code' on all 6516 rows."
  },
  {
   "claim": "Measured rubric effect: baseline re-sample opens 10.7%, category rubric 10.9% (z=+0.06), per-problem hints 16.4% (4B) and 32.3% (14B, accuracy 27.3%->37.4%); category rubric indistinguishable from baseline across 3 variants",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "README.md:127 '기저(무비계 재추첨)   탐색 개방 10.7%', :128 '카테고리 루브릭        10.9%   z=+0.06', :129 '문제별 힌트            16.4% (4B) · 32.3% (14B, 정답률 27.3%→37.4%)', :133 '세 판(절차지시 / 조건부 / 도구메뉴) 모두 같은 결과'."
  },
  {
   "claim": "The RUSCA implementation (rusca package, rusca_scaffold_agent, rusca_agent_loop.yaml, t15_multitask_build.py/load_rubrics, rl_validate_rubrics.py) is absent from the tree; grep over all 47 files finds only references in README.md, MATH_REWARD.md, and the reward file comments",
   "verdict": "confirmed",
   "correction": "Absence confirmed (47 non-pycache files). The hit list in the evidence is incomplete, though: case-insensitive grep for rusca|load_rubrics|static_pack|scaffold_rank|agent_loop|rl_validate_rubrics|t15_multitask_build also hits README.md:5,10 (tags/RuscaRL), bundle :11 (RuscaRL 비계) and :1082 (agent_loop.py:1080), rl_code_v1/reward/t15_reward_dispatch.py:17 (agent_loop.py mention), and rl_code_v1/sample.jsonl + all three parquets (scaffold_rank inside extra_info.rubrics data). None is an implementation.",
   "evidence": "`find sources -type f -not -path '*/__pycache__/*' | wc -l` = 47; grep output listed above; no file named rusca*, *agent_loop*.yaml, t15_multitask_build.py, or rl_validate_rubrics.py exists."
  },
  {
   "claim": "diff of the two copies: 1,399-line unified diff, 203 removed / 1,028 added, only 4 shared def names; effectively a rewrite",
   "verdict": "refuted",
   "correction": "1,399 lines and 4 shared defs are correct, but the removed/added counts are wrong: the diff removes 217 lines and adds 1,128 (single hunk `@@ -1,268 +1,1179 @@` with 51 context lines: 268-51=217, 1179-51=1128). The 203/1,028 figures come from counting only `^-[^-]`/`^+[^+]` lines, which drops the 14 removed and 100 added blank lines.",
   "evidence": "Regenerated diff at /scratch/r919a03/code_verl_test/data/processed/analysis/diff_v2.patch: wc -l = 1399; grep -c '^-' minus header = 217; grep -c '^+' minus header = 1128; grep -c '^-$' = 14; grep -c '^+$' = 100; context lines 51; shared `^def` names: compute_score, compute_score_dict, extract_answer, is_equivalent."
  },
  {
   "claim": "Bundle copy is the newer version by content (version tag reward-v1, generated from synth_T01/src, references validation rounds 8R/9R, 20k/88K full-set runs, DDCA); rl_code_v1 copy is the earlier stub-fill and MATH_REWARD.md states math data was not yet built; rl_code_v1 mtimes are uniformly normalized to 2026-09-02 00:00:00 so mtime is not informative",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "bundle :44-45 '이 파일은 생성물이다… synth_T01/src/', :380 '(실측 8R)', :961 '(실측 9R 놓침 3종)', :25 '20k 전수 17,313회', :219 '실측 88K 전수', :1071 `__version__ = \"reward-v1\"`, :1151 'ray_trainer.py:315'; V:2-12 stub-fill description; MATH_REWARD.md:139-147 '수학 데이터는 못 만들었습니다'; HANDOFF.md:241 'MATH_REWARD.md 수학 보상 (이번 범위 밖 — 참고용)'; find -printf mtimes: every rl_code_v1 file = 2026-09-02 00:00:00, bundle files 2026-08-28 17:58-18:05."
  },
  {
   "claim": "Observed behavioral difference: '\\boxed{3} or \\boxed{4}' vs gold '4' scores 1.0 in rl_code_v1 (last boxed) but 0.0 in bundle (hedge joined into a list)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "Runtime: B score 0.0 with math_match_tier=4.0 (structured tier: joined '3, 4' vs single gold); V score 1.0 via path 'string' (last boxed '4'). Source: bundle :383-386 hedge join, _HEDGE_RE :368; V:81-83 `return boxed[-1].strip()`."
  },
  {
   "claim": "In this environment (no math_verify, no antlr4) the bundle reports backend sympy_latex but parse_latex throws, so '\\boxed{x+1}' vs '1+x' scores 0.0 in bundle and 1.0 in rl_code_v1 via its separate sympify path",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "Runtime: math_verify ModuleNotFoundError, antlr4 ModuleNotFoundError, sympy 1.14.0; B.symbolic_backend()=='sympy_latex'; `parse_latex(r'\\frac{1}{2}')` raises ImportError 'LaTeX parsing requires the antlr4 Python package'; B score 0.0 (match_tier 11, sym_used 1.0, sym_error 0.0); V score 1.0 path 'sympy'. Source: bundle :933-948 import-only probe, :1024-1027 parse_latex; V:29-42 separate probes, :179-180 sympify."
  },
  {
   "claim": "The code reward already implements the same contract (24-key _KEYS template, _clean type coercion, identical _overlong formula, answer_match = resolved only)",
   "verdict": "confirmed",
   "correction": "Arithmetic is identical; guard differs: the code reward's _overlong silently skips the penalty when valid_response_length is None (:94 `if rl is not None and ml and OVERLONG_BUFFER > 0`) rather than raising like the bundle.",
   "evidence": "rl_code_v1/reward/t15_code_reward.py:40-50 _KEYS with 24 entries (counted); :74-83 _clean; :86-102 _overlong with exceed/frac/pen identical to bundle :1113-1117; :151-152 `out[\"answer_match\"] = 1.0 if r.get(\"resolved\") else 0.0`."
  },
  {
   "claim": "Code track relaxes determinism (harness accepts 1 of 2 runs agreeing) and classifies timeouts/sif absence as infra_* with infra_excluded=1 rather than scoring 0",
   "verdict": "confirmed",
   "correction": "Precisely: the harness runs the first 5 rows twice and passes if at least max(1, n//2) rows agree on score (:104-109). INFRA_SCORE defaults to 0.0 (:36) — the score is still 0.0 by default; what differs is the infra_excluded=1 flag for the caller to drop the row.",
   "evidence": "rl_code_v1/harness/t15_code_harness.py:5 '결정성 검사 완화 — flaky test 대비 2회 중 1회 일치로 판정', :103-109; rl_code_v1/reward/t15_code_reward.py:34-36 (INFRA_SCORE env, default 0.0, '`infra_excluded=1` 로 표시'), :126-128 `infra = kind.startswith(\"infra_\")`, :143 `\"infra_excluded\": 1.0 if infra else 0.0`."
  },
  {
   "claim": "Dispatcher builds the union key template at import time because verl builds metric arrays from the first row's keys (agent_loop.py:1080); it coerces None/NaN/non-scalar values and permits int/float/str",
   "verdict": "confirmed",
   "correction": "Also: bools are passed through untouched (:104-105), and the template union covers only the external base dispatcher and the code reward (:81-82) — the math scorer is not part of it.",
   "evidence": "rl_code_v1/reward/t15_reward_dispatch.py:15-21 (키 합집합… `experimental/agent_loop/agent_loop.py:1080`), :79-84 `_TPL.update(_base_template()); _TPL.update(_code_template())` at import, :94-113 _coerce: None/NaN/inf → template default, `elif not isinstance(v, (int, float, str))` → default, count in dispatch_none_coerced."
  }
 ],
 "additional_findings": "1. Bundle docstring formula contradicts the code. /scratch/r919a03/code_verl_test/sources/t01_math_reward_rubric/t01_math_reward.py:4 says `score = answer_match × overlong_penalty`, but :1152 computes `float(base + ov[\"overlong_penalty\"])` (runtime: base 1.0 + penalty -0.6484375 = 0.3515625). Multiplication would give 0 whenever the penalty is 0. The docstring is stale/wrong, like the :1165 tier comment and the :19-20 tier order (docstring lists textcase · annotation · gloss; code registers gloss, textcase, annotation at :779/:790/:798).\n\n2. The symbolic tier swallows backend exceptions, so the \"not silent\" guarantee does not hold. `_eq_symbolic_uncached` wraps everything in `try/except Exception: return None` (:1000-1022) and `_sympy_probe` likewise returns None on `.subs` failure (:1035-1038). A returned None is not an error for `is_equivalent` (:1057-1063), so `math_sym_error` and `math_scorer_error` stay 0.0. Meanwhile `symbolic_backend()` (:933-948) only tests importability, so `math_sym_used=1.0` is reported. Runtime in this environment: `\\boxed{x+1}` vs `1+x` → score 0.0, math_match_tier 11, math_sym_used 1.0, math_sym_error 0.0, math_scorer_error 0.0. The bundle therefore degrades silently in exactly the antlr4-missing configuration that V's import-time `parse_latex` probe (V:36-42, MATH_REWARD.md:59-64) was written to expose. The report's §1.3 statement that exceptions are \"recorded rather than swallowed\" is true only at the tier boundary.\n\n3. An in-tree 31-case fixture exists and the bundle fails it twice. /scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/math_fixture.py (the report's UNKNOWN list mentions only the missing kit harness; MATH_REWARD.md:90 cites it as build/math_fixture.py) contains CASES with 22 \"same\" + 9 \"different\" (matches MATH_REWARD.md:92-95). Running both scorers over it here: V passes 31/31; B fails 2: ('x+1' vs `\\boxed{1+x}`, antlr4 absence per finding 2) and ('42' vs '설명\\n#### 42', because B deliberately dropped the GSM8K `####` extractor — V:53,87-89 has it; B:431 says no loose fallback and EXTRACTORS :370-425 have no `####`). Any dataset using `####` gold-marking would score 0 with the bundle.\n\n4. Another behavioral divergence, this time in B's favor: `\\boxed{[-1,1]}` vs gold `[-1,1)` scores 1.0 in V (V:157-165 `_as_collection` distinguishes only `{`=set vs seq and ignores the closing bracket type) but 0.0 in B (:618-621 requires (op,cp)==(og,cg)). Runtime confirmed.\n\n5. The dispatcher has no `t01_*` route in code. t15_reward_dispatch.py:5 header says `t01_* → T01_SCORER (수학)` and bundle :39 says \"data_source 가 t01_* 로 시작하면 T15 디스패처가 여기로 보낸다\", but compute_score_dict at :116-129 routes CODE_SOURCES to the code reward and everything else to `_BASE` (the external `t15_reward_multi.py` at T15_DIR=/scratch/r919a13/data/T15_longctx, :34,:48, not in the tree) or raises RuntimeError. Neither reward/math/t01_math_reward.py nor the bundle is imported anywhere in rl_code_v1 (`grep -rn t01 rl_code_v1 --include=*.py` hits only comments and the math file itself). Consequently the import-time `_TPL` key union (:79-84) contains no math keys; whether math rows can share a batch with code rows without violating invariant 1 depends on the absent base dispatcher — UNKNOWN.\n\n6. Row-count mismatch: MATH_REWARD.md:128 reports the code-profile rubric validation over \"6,518행\", but the shipped parquets have 6,516 (core_train) + 162 (core_val) = 6,678 (= verl_example.sh:25 \"6,678건\") and 16,464 (extended). No shipped file has 6,518 rows.\n\n7. Variant identification for the decay table: variants live in `extra_info.variant_type` (and `_source_meta.variant_type`), not `variant`. Six values: swe_32k, swe_64k, swe_128k, ut_function, ut_pytest, ut_stdio. Dominant criteria counts per variant in core_train: swe_32k 6 (344 rows), swe_64k 6 (258), swe_128k 6 (133), ut_function 5 (2437; 126 rows have 6 when impl_hint is present), ut_pytest 6 (1963), ut_stdio 5 (1255). In that order this reads 6 6 6 5 6 5, matching MATH_REWARD.md:130 exactly — an inference, not documented. The report body's statement that sample.jsonl rows show counts \"6,6,6,5,6,5 in some order\" is wrong: sample.jsonl has swe_32k/64k/128k with 6 and three ut_function rows all with 5 (6,6,6,5,5,5).\n\n8. The training data itself is absent. README.md:16,28-39 describe rl_5k_ko.jsonl / rl_5k_en.jsonl (4,911 rows, uid join key, gt vs answer fields); `find sources -iname '*rl_5k*'` finds nothing, and the bundle directory holds only README.md, rubrics/rubric_math.jsonl, t01_math_reward.py. So index==uid, 100% coverage (README:91), and the ko/en rubric split vs data language are verifiable only from README text.\n\n9. Minor contract-consistency notes: bundle :38 says `custom_reward_function ... name=compute_score` while README.md:52 and :114 say `name=compute_score_dict`; V:240 sets at_response_limit only when rl is truthy (`rl and ml and rl >= ml`) whereas bundle :1112 uses `rl is not None`, so a 0-token response at a 0 limit differs (edge case only). The code reward's `_overlong` returns raw `pen`/`frac` (:99) and relies on `_clean` (:153) for float coercion, unlike the bundle which wraps in float() at :1118-1122.\n\n10. Whether passing `parsing_timeout=None` / `timeout_seconds=None` actually disables math_verify's wall-clock timeout (bundle :989-998, :1009, :1019) cannot be checked here: math_verify is not installed, so `mv_timeout_kw` is never exercised in this environment."
}