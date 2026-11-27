{
 "corrections": [
  {
   "claim": "Local sources contain zero hits for gspo, token.mean/token_mean, norm_adv, hierarch, sampler and multi.task; GSPO, token-mean, std-normalisation and the hierarchical sampler have no local evidence.",
   "verdict": "confirmed",
   "correction": "Confirmed under the report's stated scope (data files excluded). Caveat: with data files included, 'gspo' (15), 'hierarch' (317) and 'sampler' (2) do match, but only inside problem text/random strings (e.g. '...oocgspoupmck...' in t15_code_unittest.full.jsonl, 'Telemetry::Sampler' in t15_code_swesmith.full.jsonl) - not configuration.",
   "evidence": "Re-ran grep -rIi with the same exclusions over /scratch/r919a03/code_verl_test/sources: gspo 0, token.mean 0, token_mean 0, norm_adv 0, hierarch 0, sampler 0, multi.task 0 (all 25 pattern counts in the report reproduced exactly); data/processed/analysis/step1_grep.txt is 1,635 lines."
  },
  {
   "claim": "The only local GRPO config lines are algorithm.adv_estimator=grpo, actor.use_kl_loss=False, rollout.n=8, lr=1e-6, ppo_mini_batch_size=32 in the example script.",
   "verdict": "confirmed",
   "correction": "Line numbers exact. Note the same script also fixes data.train_batch_size=64, max_prompt_length=32768, max_response_length=15360, truncation=error, filter_overlong_prompts=True (:37-41) and trainer.total_epochs=1 (:56); the header (:2-4) says it is illustrative, not the production launch.",
   "evidence": "sources/rl_code_v1/verl_example.sh:33 (adv_estimator=grpo), :44 (lr=1e-6), :45 (ppo_mini_batch_size=32), :46 (use_kl_loss=False), :47 (rollout.name=vllm), :48 (rollout.n=8)"
  },
  {
   "claim": "rollout.n must be >= 8 because groups with all-success/all-fail have zero advantage: n=4 24.2%, n=8 6.3%, n=16 0.6%.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "sources/rl_code_v1/verl_example.sh:61-64 ('rollout.n 은 8 이상', 'n=4 24.2% n=8 6.3% n=16 0.6%'); sources/rl_code_v1/HANDOFF.md:142 ('rollout.n 은 8 이상'), :144-148 table (4 24.2% / 8 6.3% / 16 0.6%), :150"
  },
  {
   "claim": "RUSCA launch uses default_agent_loop=rusca_scaffold_agent, agent_loop_config_path=rusca_agent_loop.yaml, +rollout.custom.rusca.{enable,profile,total_steps}, calculate_log_probs=False, custom_reward_function.name=compute_score_dict, with PYTHONPATH pointing at a missing 'rusca' package.",
   "verdict": "confirmed",
   "correction": "none (profile value is 'math'; total_steps=$STEPS). No 'rusca' package, rusca_agent_loop.yaml, or 'rollout.custom' key exists locally or in upstream verl v0.9.0 (rollout.yaml has only custom_async_server/custom_backend_module).",
   "evidence": "sources/t01_math_reward_rubric/README.md:105 (PYTHONPATH=/path/to/rusca), :107-111 (agent keys), :112 (calculate_log_probs=False), :113-114 (custom_reward_function.path/name=compute_score_dict); grep 'custom' verl-0.9.0/verl/trainer/config/rollout/rollout.yaml -> lines 186,247,259-268,298-300 only"
  },
  {
   "claim": "calculate_log_probs=True is forbidden with RUSCA because rollout log-probs are conditioned on the scaffold and would break the importance ratio; static_pack must not be set.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "sources/t01_math_reward_rubric/README.md:117-118 ('calculate_log_probs=True 와 병용 금지 — rollout log-prob은 비계 조건 값이라 old로 쓰면 importance ratio가 어긋난다'), :119-120 ('static_pack 은 지정하지 않는다')"
  },
  {
   "claim": "Locally, the rubric scaffold is injected into the prompt only during roughly the first 22% of training; the reward is rule-based end-to-end and the scorer never reads rubrics; advantage is not touched.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "sources/t01_math_reward_rubric/README.md:15 ('롤아웃 전, 학습 초반 22%만'), :18-19 ('채점기는 루브릭을 읽지 않는다 ... 보상은 처음부터 끝까지 rule 기반'); sources/t01_math_reward_rubric/t01_math_reward.py:11-12; sources/rl_code_v1/docs/MATH_REWARD.md:116-118 ('advantage 에는 개입하지 않음')"
  },
  {
   "claim": "Validated local decay table lam(i=0): step 0 -> 1.0000, step 10 -> 0.5000, step 12 -> 0.0067 (scaffold fully removed at the 24% point), step 50 -> 0; injected criteria per variant 6 6 6 5 6 5 -> 3 3 3 3 3 3 -> 0.",
   "verdict": "confirmed",
   "correction": "Values exact. Important omitted context: the table header reads '검사 6,518행 프로파일=code' - it is the CODE-profile validation (six code variants), not a math-profile run; the math rubric has exactly 3 criteria/row so its injected counts would differ. Also 6,518 rows matches neither the parquet train count (6,516) nor core total (6,678).",
   "evidence": "sources/rl_code_v1/docs/MATH_REWARD.md:128 ('검사 6,518행  프로파일=code'), :129-134 (table); parquet inspection: t15_code_rl_core_train.parquet 6,516 rows, val 162; verl_example.sh:25 '6,678건'"
  },
  {
   "claim": "The local decay values numerically reproduce RuscaRL's sigmoid lambda_step(t)=1/(1+e^{alpha(t-t0)}) with alpha=125, t0=0.2 over 50 steps (t=0.2 -> 0.5; t=0.24 -> 1/(1+e^5)=0.0067). This is a computed consistency check, not a statement in the files.",
   "verdict": "confirmed",
   "correction": "Recomputed: steps 0/10/12/50 of 50 with alpha=125, t0=0.2 give 1.0000 / 0.5000 / 0.0067 / 0.0000, matching MATH_REWARD.md:130-133 exactly. Correctly labelled as inference; the local files never state alpha, t0 or a sigmoid.",
   "evidence": "python: 1/(1+exp(125*(t-0.2))) for t in {0,0.2,0.24,1.0} -> 1.0, 0.5, 0.0067, 0.0; grep 'decay|schedule|sigmoid' over sources -> 0 hits; formula in data/processed/analysis/ruscarl_v7.txt (Eq. 3 text: lambda_{S,i}=1/(1+e^{alpha(t-t0)}) x (G-i)/(G-1))"
  },
  {
   "claim": "Math-profile scaffold drop order: answer_hint/step_hint(0) -> strategy/subgoal(1) -> key_condition(2) -> show_work/self_check(3) -> answer_format/no_skip(4); rubric_profile='math'.",
   "verdict": "confirmed",
   "correction": "none. Note the local math rubric only contains verify kinds strategy/subgoal (rank 1) and key_condition (rank 2); ranks 0, 3, 4 named in the drop order do not occur in rubric_math.jsonl.",
   "evidence": "sources/rl_code_v1/docs/MATH_REWARD.md:120-122; python over rubrics/rubric_math.jsonl: scaffold_rank {1: 9822, 2: 4911}, verify {strategy, subgoal, key_condition} one each per row"
  },
  {
   "claim": "Rubric rows follow the load_rubrics() schema of the missing t15_multitask_build.py: {index, criteria:[{criterion, points, tags:{judge, inject, scaffold_rank, scaffold_kind, verify, reward}}]}, joined on extra_info.index == uid; the builder raises if a rubric is missing.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "sources/t01_math_reward_rubric/README.md:72 (t15_multitask_build.py load_rubrics), :76-81 (schema), :84-89 (index = uid, 'T15 빌더는 extra_info.index 로 루브릭을 붙이고, 없으면 즉시 예외'), :95-100 (builder hookup, rubric_profile='math'); python: every jsonl row has exactly keys {index, criteria}, index prefix 'kd::', 4,911 unique"
  },
  {
   "claim": "Math rubric file has 4,911 rows with exactly 3 criteria each; tags scaffold_rank in {1,2}, verify in {strategy, subgoal, key_condition}, inject=true, judge=null, reward=false, points in {3.0, 2.0}. Code parquet rubrics have 5-6 criteria with scaffold_rank 0-4, scaffold_kind='hint', verify in {failing_test, approach, edge_cases, tests_pass, output_format, no_extra, complexity, impl_hint}.",
   "verdict": "confirmed",
   "correction": "none (additional detail: math scaffold_rank pattern is (1,1,2) on every row; points 3.0 x 5,926 / 2.0 x 8,807; code rubrics: 5 criteria x 3,692 rows, 6 x 2,824; code judge=false, inject=true, reward=false).",
   "evidence": "python over sources/t01_math_reward_rubric/rubrics/rubric_math.jsonl (rows 4911; criteria/row {3: 4911}; scaffold_rank {1: 9822, 2: 4911}; judge None x 14733; reward False x 14733) and sources/rl_code_v1/data/parquet/t15_code_rl_core_train.parquet extra_info.rubrics (scaffold_rank {0:2824,1:6516,2:12297,3:735,4:13032}; scaffold_kind 'hint' x 35404; verify set as claimed)"
  },
  {
   "claim": "DDCA locally: answer_match must be a pure 0/1 correctness flag because DDCA forms the correct-answer cluster from it (cited as ray_trainer.py:315) and mixing penalties/partial credit would pollute the length signal; DDCA reads score, answer_match, score_before_overlong.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:6-8, :1150-1151 ('DDCA가 이 값으로 정답 클러스터를 나눈다(ray_trainer.py:315)'), :1152-1153 (score = base + penalty; answer_match = base); sources/rl_code_v1/reward/t15_code_reward.py:14-18 ('DDCA 가 쓰는 3키'), :151-152; sources/rl_code_v1/docs/REWARD_DESIGN.md:224-225"
  },
  {
   "claim": "DDCA is a public method: 'Think Dense, Not Long: Dynamic Decoupled Conditional Advantage for Efficient Reasoning', Peng et al., arXiv:2602.02099 (Feb 2026): A_i = A_i^acc - beta*A_i^len; C={r^acc=1}; r_i^len = Sigmoid((|y_i|-mu_C)/sigma_C); A_i^len = (n/N)*(r_i^len - RLOO mean over C) for y_i in C, else 0; beta in {0.2,0.3,0.5}.",
   "verdict": "confirmed",
   "correction": "none (z-score is Eq. 11; beta=0.3 is the default in the ablation; training max response is 8192 with a 16K vLLM context - the report's 'max 16K tokens' refers to the evaluation limit).",
   "evidence": "data/processed/analysis/ddca_v1.txt: 'arXiv:2602.02099v1 [cs.CL] 02 Feb 2026 ... Keqin Peng'; Eq. (9) 'A_i = A_i^acc - beta * A_i^len'; C={y_j | r_j^acc=1}; Eq. (11) z_i=(|y_i|-mu_C)/sigma_C; Eq. (12) r_i^len=Sigmoid(z_i); Eq. (13) A_i^len=(n/N)*(r_i^len - 1/(n-1) sum_{j in C, j!=i} r_j^len), 0 for y_i not in C; 'beta in {0.2,0.3,0.5}'"
  },
  {
   "claim": "RuscaRL (arXiv 2508.16949) scaffolding: lambda_i=(G-i)/(G-1); lambda_step(t)=1/(1+e^{alpha(t-t0)}); lambda_{S,i}=lambda_step(t)*lambda_i (Eq. 3); |R_S|=round(lambda_S*|R|); Table 3: alpha=125, t0=0.2, G=8, lr 1e-6, batch 64, mini 32, KL loss coef 1e-3, entropy 0, grader Qwen3-32B.",
   "verdict": "confirmed",
   "correction": "none (Table 3 additionally lists Temperature 1.0, Top-P 1.0, Top-K -1, max response 4096, 5 epochs; t0=0.1 for Qwen3-30B-A3B, 0.15 for Llama-3.1-8B, 0.3 for Llama-3.2-3B).",
   "evidence": "data/processed/analysis/ruscarl_v7.txt: 'lambda_i = (G-i)/(G-1) for the i-th sample in the group of size G'; Eq. (3) 'lambda_{S,i}=lambda_step(t) x lambda_i = 1/(1+e^{alpha(t-t0)}) x (G-i)/(G-1)'; '|R_S| = round(lambda_S x |R|)'; 'Table 3: ... Step Sigmoid (alpha = 125, t0 = 0.2) ... Linear ... Grader Model: Qwen3-32B (non-thinking) ... GRPO ... Rollout Samples per Prompt: 8 ... Learning Rate: 1e-6 (Constant) Training Batch Size: 64 Mini Batch Size: 32 KL Loss Coefficient: 1e-3 Entropy Coefficient: 0 Epochs: 5'"
  },
  {
   "claim": "RuscaRL injects criteria with the Box D.2 template ('You are a helpful assistant. For this question, please consider the following evaluation criteria: IMPORTANT POINTS TO INCLUDE ... IMPORTANT POINTS TO AVOID ... Do not mention or reference these evaluation criteria ...'), rewards with an LLM grader (b_i in {0,1}, s=b*p, S=sum s_i/S_total, r_i=S_i), and computes training log-probs without the scaffold (pi_theta(o|q,o<t) rather than pi_theta(o|q,R_S,o<t)).",
   "verdict": "confirmed",
   "correction": "none (S formula is the paper's Eq. (4); the theoretically unbiased mixed ratio is Eq. (7) in App. C.6 and is rejected for high variance).",
   "evidence": "data/processed/analysis/ruscarl_v7.txt: 'Box D.2: Scaffolding Prompt Template. You are a helpful assistant. For this question, please consider the following evaluation criteria: IMPORTANT POINTS TO INCLUDE ... IMPORTANT POINTS TO AVOID ... IMPORTANT: Do not mention or reference these evaluation criteria'; 'b_i = G(q,o,c_i) in {0,1}'; 's = b ⊙ p'; 'S_total = sum_j p_j'; Eq. (4) 'S = sum s_i / S_total'; 'We directly adopt this rubric-based score S as our reward: r_i = S_i'; 'the log probability computation in training is based on pi_theta(o_{i,t}|q,o_{i,<t}) rather than pi_theta(o_{i,t}|q,R_S,o_{i,<t}) ... see Appendix C.6'; Eq. (7) 'rho = pi_theta(o|q,o<t)/pi_theta_old(o|q,R_S,o<t) ... can suffer from high variance'"
  },
  {
   "claim": "GSPO (arXiv 2507.18071): s_i(theta) = (pi_theta(y_i|x)/pi_old(y_i|x))^{1/|y_i|} = exp(mean_t log ratio); J_GSPO = E[(1/G) sum_i min(s_i A_i, clip(s_i,1-eps,1+eps) A_i)]; clipping ranges 3e-4/4e-4 vs GRPO 0.2/0.27.",
   "verdict": "refuted",
   "correction": "The formulas and clip ranges are correct, but the equation numbering ('Eq. 4-5') is wrong. In the arXiv HTML (v2) that the report extracted: Eq. (4) is the importance-sampling identity E_{z~pi_tar}[f(z)] = E_{z~pi_beh}[pi_tar/pi_beh f(z)]; Eq. (5) is J_GSPO; Eq. (6) is the group advantage A_i=(r-mean)/std; Eq. (7) is the sequence ratio s_i(theta)=(pi_theta(y_i|x)/pi_old(y_i|x))^{1/|y_i|}. Eq. (2)/(3) are the GRPO objective/ratio.",
   "evidence": "data/processed/analysis/gspo.txt: '...E_{z~pi_tar}[f(z)] = E_{z~pi_beh}[...]. (4)'; 'J_GSPO(theta)=E[... (1/G) sum_i min(s_i(theta) A_i, clip(s_i(theta),1-eps,1+eps) A_i)], (5)'; 'A_i = (r(x,y_i)-mean)/std, (6)'; 's_i(theta)=(pi_theta(y_i|x)/pi_theta_old(y_i|x))^{1/|y_i|}=exp(...). (7)'; 'In GSPO, we set the left and right clipping ranges in Equation (5) to 3e-4 and 4e-4 ... GRPO ... Equation (2) to 0.2 and 0.27'; header 'arXiv:2507.18071v2 [cs.LG] 28 Jul 2025'"
  },
  {
   "claim": "verl v0.9.0 GSPO policy loss hard-codes loss_agg_mode='seq-mean-token-mean' in its agg_loss call, so actor.loss_agg_mode=token-mean does not affect the GSPO policy term; loss_agg_mode still governs entropy and KL aggregation.",
   "verdict": "confirmed",
   "correction": "none (the function's own loss_agg_mode parameter at :1551 is likewise ignored for the pg term; kl_loss_coef is only consumed in losses.py:140-142, so losses.py is the sole KL/entropy path in 0.9.0).",
   "evidence": "data/processed/analysis/verl_src/verl-0.9.0/verl/trainer/ppo/core_algos.py:1545 (@register_policy_loss('gspo')), :1551 (loss_agg_mode param), :1603-1606 ('pg_loss = agg_loss(loss_mat=pg_losses, loss_mask=response_mask, loss_agg_mode=\"seq-mean-token-mean\", **config.global_batch_info)'); verl/workers/utils/losses.py:124-125 (entropy agg with loss_agg_mode), :136-137 (kl agg with config.loss_agg_mode); grep kl_loss_coef verl/workers -> losses.py:140,142 and config/actor.py:133,178 only"
  },
  {
   "claim": "verl v0.9.0 defaults: algorithm.adv_estimator=gae, norm_adv_by_std_in_grpo=True (std division with epsilon=1e-6; False = mean-only), actor.loss_agg_mode=token-mean, policy_loss.loss_mode=vanilla, clip_ratio 0.2, use_kl_loss=false, kl_loss_coef=0.001, kl_loss_type=low_var_kl, entropy_coeff=0.",
   "verdict": "confirmed",
   "correction": "none (also clip_ratio_low/high 0.2/0.2 at :39-42, clip_ratio_c 3.0 at :83, ppo_epochs 1 at :119).",
   "evidence": "verl-0.9.0/verl/trainer/config/ppo_trainer.yaml:73-74 (adv_estimator: gae), :76-77 (norm_adv_by_std_in_grpo: True); verl/trainer/config/actor/actor.yaml:36 (clip_ratio: 0.2), :61 (loss_mode: 'vanilla'), :86 (loss_agg_mode: token-mean), :93 (entropy_coeff: 0), :103 (use_kl_loss: false), :113 (kl_loss_coef: 0.001), :116 (kl_loss_type: low_var_kl); verl/trainer/ppo/core_algos.py:272 (epsilon=1e-6), :273 (norm_adv_by_std_in_grpo=True), :325-328 (divide by id2std+epsilon if True else mean-only)"
  },
  {
   "claim": "verl v0.9.0 has no data.sampler.class_path/class_name; create_rl_sampler only uses data.shuffle/data.seed. The key existed in v0.5.0-v0.7.0 (AbstractSampler(data_source, data_config), dataloader_num_workers must be 0) and was removed by v0.8.0; v0.9.0's V1 trainer offers trainer.v1.sampler.custom_sampler.{path,name} + sampler_kwargs, which must be a ReplayBuffer subclass.",
   "verdict": "confirmed",
   "correction": "Confirmed with one nuance: 'must be a ReplayBuffer subclass' is only stated in the docstring (trainer_base.py:145-146); the code does load_extern_type and instantiates without any issubclass/isinstance check (:153-154, :188). create_rl_sampler spans utils.py:140-168 (not 170).",
   "evidence": "verl-0.9.0/verl/trainer/ppo/utils.py:140-168 (only data_config.shuffle / get('seed')); grep 'sampler' verl-0.9.0/verl/trainer/config/data/legacy_data.yaml -> no match; ppo_trainer.yaml:221-222 (use_v1: true), :249-272 (sampler.custom_sampler.path/name null, sampler_kwargs {}); verl/trainer/ppo/v1/trainer_base.py:142-156, :188; fetched raw tags: v0.7.0 legacy_data.yaml:110-117 (sampler.class_path/class_name, 'AbstractSampler interface'), v0.7.0 main_ppo.py:411-425 (curriculum_class(data_source=dataset, data_config=data_config); assert isinstance AbstractSampler; assert dataloader_num_workers == 0), v0.5.0 and v0.6.0 legacy_data.yaml:94-95 (class_path), v0.8.0 main_ppo.py:348 create_rl_sampler with no class_path branch (grep class_path -> 0 in v0.8.0 main_ppo.py and legacy_data.yaml)"
  },
  {
   "claim": "verl v0.9.0 agent loop: rollout.agent.agent_loop_config_path (null; YAML list of {name,_target_,kwargs}) is loaded into a registry; rollout.agent.default_agent_loop=single_turn_agent is used when the dataset has no agent_name field; reward_extra_info keys are taken from the first sample.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "verl-0.9.0/verl/trainer/config/rollout/rollout.yaml:244-245 (default_agent_loop: single_turn_agent, 'if agent_name not set in RL dataset'), :247-257 (agent_loop_config_path: null with name/_target_/kwargs example); verl/experimental/agent_loop/agent_loop.py:486-491 (register -> _agent_loop_registry), :548-553 (OmegaConf.load, registry[name]=config), :624-626 (fills non_tensor_batch['agent_name'] from config.agent.default_agent_loop), :1101-1104 (reward_extra_keys = list(reward_extra_infos[0].keys())); single_turn_agent_loop.py:28 @register('single_turn_agent'); tool_agent_loop.py:99 @register('tool_agent')"
  },
  {
   "claim": "verl v0.9.0 LoRA keys: model.lora_rank=0 (positive enables), lora_alpha=16, target_modules=all-linear, exclude_modules=null; docs require rollout.load_format=safetensors, recommend lora_rank>=32, layered_summon=True and use_shm=True; rollout.load_format default is dummy.",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "verl-0.9.0/verl/trainer/config/model/hf_model.yaml:42-43 (lora_rank: 0, 'Set to positive value to enable LoRA'), :46 (lora_alpha: 16), :49 (target_modules: all-linear), :52 (exclude_modules: null), :19 (use_shm: False); verl/trainer/config/rollout/rollout.yaml:98-100 (load_format: dummy), :103 (layered_summon: False); docs/advance/ppo_lora.rst:35-37 ('rollout.load_format=\"safetensors\": required'), :51-52 (use_shm=True, layered_summon=True recommended), :171 ('recommended to set lora_rank to be>=32'), :197-198"
  },
  {
   "claim": "verl v0.9.0 rollout.calculate_log_probs is True in rollout.yaml but False in the RolloutConfig dataclass; when True the trainer fetches rollout_log_probs for debug metrics, and bypass mode sets old_log_probs=rollout_log_probs; otherwise old_log_probs are recomputed by the actor.",
   "verdict": "confirmed",
   "correction": "none (bypass mode is gated by algorithm.rollout_correction.bypass_mode, not by calculate_log_probs).",
   "evidence": "verl-0.9.0/verl/trainer/config/rollout/rollout.yaml:231-233 (calculate_log_probs: True); verl/workers/config/rollout.py:219 (calculate_log_probs: bool = False); verl/trainer/ppo/v1/trainer_base.py:1485-1493 (bypass_mode -> data['old_log_probs'] = data.pop('rollout_log_probs')), :1503-1512 (actor compute_log_prob -> old_log_probs), :1507-1508 (fields extend rollout_log_probs if calculate_log_probs), :1535-1536 (calculate_debug_metrics)"
  },
  {
   "claim": "verl v0.9.0 custom_reward_function keys: path=null, name=compute_score; rollout.n default 1 ('> 1 for grpo').",
   "verdict": "confirmed",
   "correction": "none",
   "evidence": "verl-0.9.0/verl/trainer/config/reward/reward.yaml:8-13 (custom_reward_function.path: null, name: compute_score), :5 (num_workers: 8); verl/trainer/config/rollout/rollout.yaml:126-127 ('number of responses ... > 1 for grpo', n: 1)"
  },
  {
   "claim": "The project's verl is a patched tree of unknown base version: local references agent_loop.py:1080, constants_ppo.py:81~103 and ray_trainer.py:315 match no upstream tag (v0.9.0 has them at agent_loop.py:1102 and constants_ppo.py:74-90; ray_trainer.py:315 is a docstring), and upstream v0.9.0 contains no answer_match/ddca/rusca code or rollout.custom.rusca keys.",
   "verdict": "confirmed",
   "correction": "Confirmed and strengthened: reward_extra_keys line is v0.9.0:1102, v0.8.0:980, v0.7.0:763, v0.6.0:697, absent in v0.5.0 (543-line file) - none is 1080. PPO_RAY_RUNTIME_ENV env_vars: v0.9.0 constants_ppo.py:73-90, v0.8.0:30-47, v0.6.0:21, v0.5.0:18 - none at 81-103. Upstream v0.9.0 also contains no 'T15_' env names, so the local assertion that T15_OVERLONG_BUFFER/PENALTY/MAXRESP 'are already propagated' (t01_math_reward.py:1075-1076) depends on the patched tree.",
   "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:1076 (constants_ppo.py:81~103), :1082 (agent_loop.py:1080), :1151 (ray_trainer.py:315); sources/rl_code_v1/reward/t15_reward_dispatch.py:17; verl-0.9.0/verl/experimental/agent_loop/agent_loop.py:1102; verl-0.9.0/verl/trainer/constants_ppo.py:73-90; verl-0.9.0/verl/trainer/ppo/ray_trainer.py:310-320 (docstring of RayPPOTrainer.__init__); grep -rli answer_match|ddca|rusca over verl-0.9.0 -> 0 files; grep 'T15_' -> 0; fetched raw tags in data/processed/analysis/_verify_old/ (v0.5.0-v0.8.0 agent_loop.py, constants_ppo.py)"
  },
  {
   "claim": "Multi-task reward dispatcher wraps the missing t15_reward_multi.py (default T15_DIR=/scratch/r919a13/data/T15_longctx): t15_repo_patch/t15_unittest_impl -> code scorer, t01_* -> T01_SCORER, t03_*/other t15_* -> base; it unions all scorers' keys at import time and coerces None/NaN/inf to template defaults.",
   "verdict": "confirmed",
   "correction": "Confirmed as documented in the docstring; note the code itself only distinguishes CODE_SOURCES vs everything-else: t01_* rows are forwarded to _BASE (the missing t15_reward_multi.py, :121-122), and with no base module any non-code data_source raises RuntimeError (:123-127). The 'T01_SCORER' slot lives inside the missing base file, not in the dispatcher.",
   "evidence": "sources/rl_code_v1/reward/t15_reward_dispatch.py:2-6 (routing table), :15-21 (key-union rationale, agent_loop.py:1080), :31 (CODE_SOURCES), :34 (T15_DIR default), :48-55 (load t15_reward_multi.py or record _base_err), :79-84 (_TPL built at import), :94-113 (_coerce None/NaN/inf/collections -> template default, dispatch_none_coerced), :116-129 (routing + raise)"
  },
  {
   "claim": "All scorers share the contract: required keys score/answer_match/score_before_overlong, identical key set every row, float/int/str/bool only, deterministic; harness checks answer_match in {0,1} and score in [-1,1].",
   "verdict": "confirmed",
   "correction": "Required keys, same-key-set, determinism and the harness checks are confirmed. The allowed-type wording differs by file: t15_code_reward.py:11 and math/t01_math_reward.py:18 say float/int/str/bool; the rubric-bundle t01_math_reward.py:32 (and its README:55) say 'float·int만' (float/int only, 21 keys - verified by executing a copy: 21 keys, all float); REWARD_DESIGN.md:230 says 'float/str 만'. The cited t01:27-33 therefore does not state 'float/int/str/bool'.",
   "evidence": "sources/rl_code_v1/reward/t15_code_reward.py:8-12 (3 invariants, 'float/int/str/bool 만'), :14-18; sources/t01_math_reward_rubric/t01_math_reward.py:32-33 ('반환 키 21개, 전 행 동일 집합, float·int만, 결정적. 필수 키 score / answer_match / score_before_overlong'); sources/rl_code_v1/reward/math/t01_math_reward.py:17-18; sources/rl_code_v1/docs/REWARD_DESIGN.md:229-231; sources/rl_code_v1/harness/t15_code_harness.py:96 (필수 3키), :98 (isinstance int/float/str/bool), :101 (answer_match ∈ {0,1}), :102 (score ∈ [-1,1])"
  },
  {
   "claim": "Overlong shaping (default off, T15_OVERLONG_BUFFER=0): exceed = valid_len - (max_len - BUFFER); frac = min(1, exceed/BUFFER); penalty = -frac*T15_OVERLONG_PENALTY; score = base + penalty; same formula as t15_reward_v3.py:543~601 and analogous to verl's DAPO overlong_reward.",
   "verdict": "confirmed",
   "correction": "Formula confirmed in all three scorers. Not identical in missing-length handling: the rubric-bundle t01 scorer raises RuntimeError when the buffer is on and valid/max length is missing (:1107-1109); t15_code_reward.py silently skips shaping when valid_response_length is None (:94); math/t01_math_reward.py treats a missing length as 0 (:237). 'Same formula as t15_reward_v3.py:543~601' is only a docstring assertion (file absent).",
   "evidence": "sources/t01_math_reward_rubric/t01_math_reward.py:1077-1079 (env defaults 0 / 1.0 / 15360), :1103 (docstring), :1107-1109 (raise), :1113-1117 (formula), :1152 (score = base + overlong_penalty); sources/rl_code_v1/reward/t15_code_reward.py:31-32, :94-98, :150; sources/rl_code_v1/reward/math/t01_math_reward.py:237-245, :248; sources/rl_code_v1/verl_example.sh:18-20; verl-0.9.0/verl/workers/reward_manager/dapo.py:122-127 (exceed_len = valid_response_length - (max_resp_len - overlong_buffer_len); overlong_reward = min(-exceed_len/overlong_buffer_len*penalty_factor, 0))"
  },
  {
   "claim": "Training parquet rows carry no agent_name column; extra_info includes index, task_tag, rubric_profile, rubrics, variant_type (swe_32k/64k/128k, ut_function/ut_pytest/ut_stdio), context_bucket, p_hat, difficulty_band (all 'learnable') - the only fields a hierarchical sampler could key on locally.",
   "verdict": "confirmed",
   "correction": "none (full extra_info key set on all 6,516 train and 162 val rows: context_bucket, difficulty_0_10, difficulty_band, exec_backend, harness, image_name, index, instance_id, lang, n_f2p, n_p2p, n_tests, p_hat, p_hat_source, repo, rubric_profile, rubrics, split, task_tag, variant_type; top-level columns data_source, prompt, ability, reward_model, extra_info, _source_meta).",
   "evidence": "python/pyarrow over sources/rl_code_v1/data/parquet/t15_code_rl_core_train.parquet (variant_type ut_function 2563 / ut_pytest 1963 / ut_stdio 1255 / swe_32k 344 / swe_64k 258 / swe_128k 133; context_bucket {0,32768,65536,131072}; difficulty_band learnable 6516; 'agent_name' in columns -> False) and t15_code_rl_core_val.parquet (162 rows, same schema)"
  },
  {
   "claim": "Referenced-but-missing artifacts: t15_reward_multi.py, t15_multitask_build.py (load_rubrics), rusca package / rusca_scaffold_agent / rusca_agent_loop.yaml, T01_MATH_SCORER_LOCATIONS.md, ALGO_CODE_MAP.md (0 hits), t01_math_harness.py (참고자료/ex/t01_math_kit), t15_reward_v3.py, _overlong_fields, build/rl_validate_rubrics.py, build/math_fixture.py, SWE_EXEC_PATHS.md, synth_T01/src/, patched verl ray_trainer.py/agent_loop.py/constants_ppo.py, and the three original bundles.",
   "verdict": "refuted",
   "correction": "Two items are wrong or unsupported. (1) 'build/math_fixture.py' is NOT missing: the script exists at sources/rl_code_v1/harness/math_fixture.py and writes build/math_fixture.jsonl and build/math_fixture_resp.jsonl - only the path in MATH_REWARD.md differs. (2) The 'three original bundles' (t15_rl_bundle.tar.gz, t01_math_kit.tar.gz, swe_code_kit.tar.gz) are never referenced in any local file (0 hits for 'tar.gz', 't15_rl_bundle', 'swe_code_kit'; 't01_math_kit' appears only as the directory 참고자료/ex/t01_math_kit at MATH_REWARD.md:109), so they are not 'referenced-but-missing' from local evidence. All other items are genuinely referenced and absent; SWE_EXEC_PATHS.md is additionally referenced at t15_code_judge.py:2 and env/pull_swesmith_images.sh:32.",
   "evidence": "sources/rl_code_v1/harness/math_fixture.py:1-9 (docstring), :51-59 ('out = \"build/math_fixture.jsonl\"', 'resp = \"build/math_fixture_resp.jsonl\"'); sources/rl_code_v1/docs/MATH_REWARD.md:90,105 ('build/math_fixture.py'); grep over sources: tar.gz 0, t15_rl_bundle 0, swe_code_kit 0, ALGO_CODE_MAP 0; find sources -maxdepth 4 -> no tar.gz; remaining references confirmed at t15_reward_dispatch.py:2,48; README.md(t01):72,105-108; REWARD_DESIGN.md:211,238; MATH_REWARD.md:4,109,125; t01_math_reward.py:44,1076,1082,1103,1151; t15_code_harness.py:2-4; t15_code_judge.py:2; pull_swesmith_images.sh:32"
  }
 ],
 "additional_findings": "1. Docstring/code mismatch in the rubric-bundle math scorer: sources/t01_math_reward_rubric/t01_math_reward.py:4 states \"score = answer_match × overlong_penalty\", but the implementation is additive, `\"score\": float(base + ov[\"overlong_penalty\"])` (:1152), with penalty in [-PENALTY, 0]. A multiplicative reading would give score <= 0 for every correct answer once shaping is on. The report quotes line 4 without flagging the inconsistency.\n\n2. The RUSCA decay table the report presents as \"validated schedule\" (MATH_REWARD.md:129-134) is explicitly a code-profile run: header line 128 reads \"검사 6,518행 프로파일=code\". No math-profile validation output exists locally, and 6,518 rows does not match the parquet (train 6,516 / val 162 / core 6,678 per verl_example.sh:25 and HANDOFF.md:84-86). The math rubric has exactly 3 criteria per row with ranks (1,1,2) only, so ranks 0/3/4 in the documented math drop order (MATH_REWARD.md:121-122) never occur in rubric_math.jsonl.\n\n3. Multi-task math+code cannot run from local files: t15_reward_dispatch.py routes every non-code data_source (including t01_*) to `_BASE` = the missing /scratch/r919a13/data/T15_longctx/t15_reward_multi.py (:34, :48-55, :121-122) and raises RuntimeError otherwise (:123-127). The \"T01_SCORER slot\" (:5; REWARD_DESIGN.md:239; MATH_REWARD.md:3) is inside that missing file. The t01 README instead points custom_reward_function directly at t01_math_reward.py with name=compute_score_dict (README.md:113-114), i.e. a math-only run, whereas verl_example.sh:51-52 uses the dispatcher with name=compute_score - two different, non-unified launch paths.\n\n4. Env-var propagation risk not surfaced by the report: t01_math_reward.py:1075-1076 says new T01_* env vars \"do not reach Ray actors\" and that T15_OVERLONG_BUFFER / T15_OVERLONG_PENALTY / T15_MAXRESP \"are already propagated (constants_ppo.py:81~103)\". Upstream verl v0.9.0 constants_ppo.py:73-90 contains no T15_* entries (grep 'T15_' over the tarball: 0 files). On stock verl the overlong shaping and MAXRESP defaults would therefore silently stay at their module defaults (0 / 1.0 / 15360) inside reward workers.\n\n5. Divergent overlong guards across the three scorers (see claim 27): rubric-bundle t01 raises on missing lengths when the buffer is on (:1107-1109); t15_code_reward.py silently disables shaping when valid_response_length is None (:94); math/t01_math_reward.py coerces a missing length to 0 (:237). With OVERLONG_BUFFER>0 the same batch could crash under one scorer and pass under another.\n\n6. Type-contract wording is inconsistent across the bundle: \"float·int만\" (t01_math_reward.py:32; README.md(t01):55), \"float/str 만\" (REWARD_DESIGN.md:230), \"float/int/str/bool 만\" (t15_code_reward.py:11; math/t01_math_reward.py:18; harness t15_code_harness.py:98). Executing a copy of the rubric-bundle scorer confirms 21 keys, all float, on a sample input.\n\n7. Batch-size inconsistency across local docs: verl_example.sh:37 sets data.train_batch_size=64; ENVIRONMENT.md:221 computes throughput from \"배치 104 × rollout.n=8 = 832 응답\"; RuscaRL Table 3 uses batch 64 / mini 32. The production batch size is UNKNOWN.\n\n8. verl v0.9.0 custom_sampler has no type enforcement: trainer_base.py:153-154 calls load_extern_type and :188 instantiates `sampler_cls(**replay_buffer_kwargs)` with no issubclass(ReplayBuffer) check; the \"must be a ReplayBuffer subclass\" statement is docstring intent (:145-146). Any class accepting those kwargs would load.\n\n9. GSPO equation numbering in the report (Eq. 4-5) is off: s_i(theta) is Eq. (7), J_GSPO is Eq. (5), the group advantage is Eq. (6), and Eq. (4) is the IS identity (data/processed/analysis/gspo.txt). The report's \"GSPO-token\" description matches Sec. 4.3.\n\n10. Minor line-range slips in the report (content otherwise correct): create_rl_sampler spans utils.py:140-168 (not 170); legacy_data.yaml custom_cls block starts at :106 (not 105); PPO_RAY_RUNTIME_ENV starts at constants_ppo.py:73 (env_vars :74-89); v0.8.0 constants_ppo.py env block is :30-47. Older-tag agent_loop reward_extra_keys lines: v0.8.0:980, v0.7.0:763, v0.6.0:697, none in v0.5.0 (fetched to data/processed/analysis/_verify_old/).\n\n11. DDCA paper setup detail: training uses max response 8192 with a 16K vLLM context, 8 prompts x 8 responses per iteration, global batch 32, lr 2e-6, KL 1e-3; the 16384 limit and temperature 0.6 / top-p 0.95 are the evaluation settings (ddca_v1.txt). The report's \"max 16K tokens\" conflates the two.\n\n12. Code rubric tags differ from math tags in a way relevant to any shared RUSCA agent: code rows use judge=false (bool) while math rows use judge=null; code scaffold_kind is the constant 'hint' while math uses 7 subject categories; code rows have 5-6 criteria with ranks 0-4 (rank 0 = 'failing_test' on SWE rows and 'impl_hint' on some unit-test rows), so the code-profile drop order is not the math one documented in MATH_REWARD.md:121-122 (no local code drop-order document exists)."
}