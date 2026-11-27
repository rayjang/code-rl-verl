# Completeness critique — what a researcher still needs before (a)–(e)

Method: re-read the five verified reports against `/scratch/r919a03/code_verl_test/sources` (read-only) and against the upstream verl v0.9.0 tree already fetched at `/scratch/r919a03/code_verl_test/data/processed/analysis/verl_src/verl-0.9.0` (abbrev. `V/`). Every "resolvable" item below was actually checked here. One scratch file written: `/scratch/r919a03/code_verl_test/data/processed/analysis/completeness/inventory.tsv` (47 bundle files: path, bytes, lines, sha256[:16]; excludes the `__pycache__` dirs that appeared under `sources/rl_code_v1/reward/` during this workflow).

Abbreviations: `S/` = `sources/rl_code_v1/`, `T/` = `sources/t01_math_reward_rubric/`.

---

## (a) Re-implementing the coding verifier

### A1. Facts the reports paraphrase but a re-implementer must copy verbatim — RESOLVABLE
| Item | Where |
|---|---|
| Extractor regexes `_FENCE`, `_DIFF_SIG`, `_GIT_HDR`, `_UNI_HDR`, `_BEGIN`, `_SR` (the `_SR` pattern tolerates `[ \t]*` around `###`, `SEARCH`, `REPLACE`, and `\r?\n`; reports' prose drops this) | `S/reward/patch_extract.py:30-39` |
| `_TESTISH`, `_DIFF_PATH` | `S/reward/t15_code_judge.py:51-53` |
| `_blank()` return schema (11 keys: resolved, n_f2p, t_f2p, n_p2p, t_p2p, err, err_kind, partial, patch_fmt, state, patch_score, touched_files) | `S/reward/t15_code_judge.py:119-123` |
| `run_one` return schema (11 keys incl. `f2p_ok`, `p2p_ok`, `wd`, `f2p_fail`, `p2p_fail`, `log_tail`) | `S/reward/swe_exec_v2.py:143-146` |
| `extract_code` fence regex (`python|py|python3`, optional) and fallback rule | `S/reward/unittest_exec.py:27-38` |
| `_PYTEST_CASE`, `_PYTEST_BROKEN`, `_PYTEST_RAN` | `S/reward/unittest_exec.py:96-102` |
| `_t.py` runner template, `_CANARY_FN`, `_CANARY_PYTEST`, `SENTINEL` | `S/reward/unittest_exec.py:165-172, :202-244` |
| `runner.sh` text (incl. conda activate fallback) | `S/reward/swe_exec_v2.py:114-123` |
| P2P-30 cap rationale (asymmetry: unseen regressions unknowable, observed regressions are certain evidence) — cited by no report | `S/docs/REWARD_DESIGN.md:122-131` |

### A2. Data-shape facts missing from all reports — RESOLVABLE (probed this session)
- Unittest `tests[i].kind` always equals the harness name: `(function,function)` 22,345 items, `(pytest,pytest)` 2,012, `(stdio,stdio)` 14,491 (core `t15_code_unittest.full.jsonl`). No other `kind` values exist.
- `entry_point` is read by **no** reward/harness/env code (`grep -rn entry_point S/reward S/harness S/env S/preflight.sh S/verl_example.sh` → empty). The dataset_audit finding that the prompt omits the function name has no code-side mitigation; a re-implementer cannot use `entry_point` as a hidden fallback without changing scoring semantics.
- Unittest instance-id families: core `opencodeinstruct` 2,501 / `kodcode` 2,012 / `rstar` 1,287 / `ko` 127; ext `opencodeinstruct` 9,082 / `kodcode` 6,562 / `ko` 820 (prefix before first `-`).

### A3. verl-side integration facts no report states — RESOLVED from `V/` (the reports left these UNKNOWN or silent)
1. **Dict returns are supported upstream**, so `custom_reward_function.name=compute_score_dict` is valid on 0.9.0: legacy path `V/verl/workers/reward_manager/naive.py:145-149` (`if isinstance(score, dict): reward = score["score"]; ... reward_extra_info[key].append(value)`); v1 path `V/verl/experimental/reward_loop/reward_manager/naive.py` (same pattern; also `remote.py:120-123`, `dapo.py:98-101`). This resolves reward_code §8.14 ("UNKNOWN whether verl can be pointed at compute_score_dict"). What remains true: **no upstream mechanism drops rows with `infra_excluded==1`** — the key only lands in `reward_extra_info`/`non_tensor_batch` (`V/verl/experimental/reward_loop/reward_loop.py:365-369`).
2. **`extra_info` handed to the scorer never contains `valid_response_length`/`max_response_length` upstream.** Legacy: `naive.py:123-127` adds only `num_turns` and `rollout_reward_scores`; v1: `reward_loop/reward_manager/naive.py:43-52` adds `tool_extra_fields`, `num_turns`, `rollout_reward_scores`. Consequence for the verifier: `_overlong` (`S/reward/t15_code_reward.py:86-102`) is inert, `resp_tokens`/`at_response_limit` are always 0, and the bundle math scorer raises `RuntimeError` if `T15_OVERLONG_BUFFER>0` (`T/t01_math_reward.py:1107-1109`). The only stock-0.9.0 injection point is the agent loop's `output.extra_fields` (merged as `tool_extra_fields` into `extra_info`, `reward_loop/reward_manager/naive.py:45-47`) — otherwise a trainer patch is required (which the project evidently had: `t01_math_reward.py:1076` cites a patched `constants_ppo.py`).
3. **Keys taken from the first row** on 0.9.0: `V/verl/experimental/reward_loop/reward_loop.py:366-369` and `V/verl/experimental/agent_loop/agent_loop.py:1101-1104` — the dispatcher's key-union rationale (`S/reward/t15_reward_dispatch.py:15-21`) still applies.
4. **Where/how the scorer runs on 0.9.0 (v1, default `trainer.use_v1: true`)**: the reward is computed per sample inside the agent-loop worker immediately after generation (`agent_loop.py:1016-1022`: `selected_reward_loop_worker_handle.compute_score.remote(data)`), dispatched to one of `reward.num_workers=8` Ray actors (`reward.yaml:5`), where a sync scorer runs in the default executor thread pool (`reward_loop/reward_manager/naive.py:74-75`) with **no per-sample timeout**. So one SWE sample can occupy a thread for up to 300+900 s (`S/reward/swe_exec_v2.py:106,128`) and total judge concurrency = 8 actors × default `ThreadPoolExecutor` width — not `T15_CODE_CONCURRENCY` (only `async_wrap.py:33` reads it; `S/verl_example.sh:71-73` nonetheless advertises it as the concurrency knob). Legacy path: `NaiveRewardManager(compute_score_timeout=None)` (`naive.py:69,130-143`) — if set, a timed-out sample returns the **float** `0.0` while other rows return dicts, which misaligns `reward_extra_info` lists (by code reading; untested).
5. `rollout.calculate_log_probs`: YAML `True` (`V/verl/trainer/config/rollout/rollout.yaml:231-233`) beats the dataclass default `False` (`V/verl/workers/config/rollout.py:219`) after Hydra load; it must be set explicitly (as the t01 README does).

### A4. Anti-hacking coverage gaps — RESOLVABLE by code reading, UNKNOWN by execution
- Root-level `pytest.ini`/`tox.ini` are outside `_TESTISH` (`t15_code_judge.py:51-52`; reward_code additional #3 notes the omission but not the consequence). Because the runner uses `python -m pytest` (cwd on `sys.path`) and does not set `PYTEST_DISABLE_PLUGIN_AUTOLOAD` (`swe_exec_v2.py:114-123`), a patch that adds `pytest.ini` with `addopts = -p <new_module>` (the module itself being a non-test file) can load an arbitrary plugin that rewrites outcomes or prints `PASSED <id>` lines (last-line-wins parser, `swe_exec_v2.py:64`). Not executable here (no SIF) — needs the container to confirm.
- The SWE container has **no resource limits at all** (no memory/pids/cpu; only `--writable-tmpfs`, `swe_exec_v2.py:127`); the tmpfs size is governed by the cluster's `apptainer.conf` `sessiondir max size` — UNKNOWN (not in any file). The unittest track's `RLIMIT_*` (`unittest_exec.py:41-63`) has no SWE counterpart.
- Timeout kill scope (child only, no `killpg`) — covered by reward_code #7; no fix path in the files.

### A5. Ground truth that was never executed — partly RESOLVABLE
- SWE gold→resolved was never run by the authors (`S/docs/REWARD_DESIGN.md:262-265`, `S/HANDOFF.md:196-199`) and cannot be run here (no SIF, no apptainer usable). UNKNOWN until images are pulled.
- Unittest gold: the function harness (2,628 core instances with `reference_solution`) needs only `python3` and could be re-verified on this host with `S/reward/unittest_exec.run_tests`; the pytest harness (2,012 + 6,562) needs `pytest` (absent here); stdio has no reference solutions at all (1,287). Reports state the counts but not that the function-harness re-verification is feasible now.
- Doctest ids (inflect, 40 instances): whether `--doctest-modules` is configured in the image is UNKNOWN; probe this session: **no** `pyproject.toml`/`setup.cfg`/`tox.ini`/`pytest.ini` appears in any of the 751 SWE prompt snapshots (only `conftest.py` in 236 rows and `setup.py` in 325), and inflect `buggy_files` contains only `inflect/__init__.py` (40/40). Only the image can answer.

### A6. Container internals — UNKNOWN (bundles/images missing)
Python/pytest/git/tar versions inside the 19 images, existence of `origin/<instance_id>` for all 751 ids, whether `/opt/miniconda3/envs/testbed` exists (assumed by `swe_exec_v2.py:116`), tar's exit code on an empty stream (reward_code #18). `images_manifest.json` carries only `image,status,layers,compressed_bytes,digest` (no timestamp, tag, or platform field; verify_images.py selects `amd64`, `:43-51`).

---

## (b) Re-implementing RUSCA scaffolding in verl 0.9.0

### B1. Integration points — RESOLVED from `V/` (not in any report)
1. **`+actor_rollout_ref.rollout.custom.rusca.*` is a legal 0.9.0 path**: `RolloutConfig.custom: Optional[dict] = None  # Extension point for custom configurations` (`V/verl/workers/config/rollout.py:233-234`). The YAML has no `custom:` line, so `+` is needed, but the dataclass accepts it. This overturns algo_evidence correction #4 ("no 'rollout.custom' key exists ... in upstream verl v0.9.0").
2. **Agent-loop contract**: instances are built per sample by `hydra.utils.instantiate(config=_agent_loop_registry[agent_name], trainer_config=DictConfigWrap(self.config), server_manager=..., tokenizer=..., processor=..., dataset_cls=..., data_config=..., tools=...)` (`V/verl/experimental/agent_loop/agent_loop.py:697-706`); `run(sampling_params, **kwargs)` receives **every** `non_tensor_batch` column (`:659`, `:707`) — so `kwargs["extra_info"]` carries `rubrics`, `rubric_profile`, `index`, and `kwargs["raw_prompt"]` the chat messages. Registration: `@register(name)` → `{"_target_": fqdn}` (`:486-491`); YAML list entries `{name, _target_, **kwargs}` via `rollout.agent.agent_loop_config_path` (`:548-553`).
3. **Scaffold-free log-probs**: the trainer pads `AgentLoopOutput.prompt_ids` (`:93`) into `prompts` (`:766-771`), and old/ref log-probs are recomputed from `prompts+responses` (`V/verl/trainer/ppo/v1/trainer_base.py:1503-1512`). Returning the **un-scaffolded** prompt ids while generating from the scaffolded ones is therefore the mechanism for the paper's `π_θ(o|q,o<t)` (RuscaRL §4.3, App. C.6). Two things must stay off: `response_logprobs` (→ `rollout_log_probs`, `:124-126`) i.e. `calculate_log_probs=False`, and `algorithm.rollout_correction.bypass_mode` (`trainer_base.py:1485-1493` sets `old_log_probs = rollout_log_probs`). Note `_cap_text_prompt_length`/prompt truncation at `:370-378, :442-450` operates on whatever prompt_ids are returned.
4. **Step and intra-group index are obtainable without a patch**: `_run_agent_loop` does not pass `trajectory["step"]`/`rollout_n` to `run()` (`:676-707`), but wraps the call in `rollout_trace_attr(step=..., sample_index=..., rollout_n=..., ...)` (`:684-691`), a `ContextVar` readable inside `run()` via `verl.utils.rollout_trace._current_trace_attributes()` (`V/verl/utils/rollout_trace.py:27-28, :309-315`). `rollout_n` is the 0-based position within a run of equal `index` values (`agent_loop.py:1156-1162`) — exactly the `i` of `lam(i=0)`. In addition the v1 trainer assigns `global_steps` as a per-sample non-tensor field (`trainer_base.py:874, :980, :1342`), so it also arrives as `kwargs["global_steps"]`. `total_steps` must come from `rollout.custom.rusca.total_steps` or `trainer.total_training_steps`.
5. **Rubric-injected text is instance-specific for rank 0** (probe): SWE `failing_test` = "Make these currently failing tests pass: <≤3 names>" (all F2P names in 300/735 rows, truncated in 435; max 210 chars); UT `impl_hint` = "Define exactly these names: …" (126 ut_function + 1,963 ut_pytest rows). Full criterion strings per `verify` kind are in the parquets (examples printed this session). Variant × criteria: swe_32k/64k/128k 6; ut_pytest 6; ut_function 5 (2,437) or 6 (126); ut_stdio 5 → the `6 6 6 5 6 5` table order is (swe_32k, swe_64k, swe_128k, ut_function, ut_pytest, ut_stdio) by inference.

### B2. Still UNKNOWN because the `rusca` package / `rl_validate_rubrics.py` / `t15_multitask_build.py` are missing
- The λ formula (paper sigmoid α=125, t₀=0.2 reproduces the 4 table points — a fit, `S/docs/MATH_REWARD.md:129-134`), the intra-group formula behind `lam(i=0)=1.0` (0-based → `(G-1-i)/(G-1)` inferred; paper's `(G-i)/(G-1)` is 1-based), the rounding of `|R_S|=round(λ·|R|)` (5×0.5→3 implies half-up/ceil, not Python `round`), and whether rank 0 is *dropped first* ("탈락 순위", `MATH_REWARD.md:121-122`) or *kept last* — the code-profile drop table exists nowhere.
- Local prompt template (paper Box D.2 vs. local), `profile` semantics beyond drop order, `static_pack`, ko/en selection, the 22 % (`T/README.md:15`) vs 24 % (`MATH_REWARD.md:132`) discrepancy, and what `rl_validate_rubrics.py` actually validated over "6,518 rows" (no shipped file has 6,518 rows).
- Math data (`rl_5k_*.jsonl`) absent → math-profile injection cannot be validated; only the code-profile parquets can.

---

## (c) Environment manifest for the 19 swesmith images

RESOLVABLE from sources: image list (`S/data/index/images_t15_code_swesmith.txt`, 19 lines, no tags → `latest` at pull time); digest/layers/compressed bytes (`images_manifest.json`, total 25.79 GB compressed; `.sif` ≈ ×1.5–2.5 per `verify_images.py:73-74`); image↔repo↔instances (1:1, per-image instance counts 40 except cantools 32 / bottle 39 — recomputed); SIF naming rule (`pull_swesmith_images.sh:33-34` ≡ `retarget_sif_paths.py:28-30`); per-instance test-file sets (F2P/P2P path parts); branch/main layout (`S/docs/ENVIRONMENT.md:99-107`); runner assumptions (`/testbed` root-owned → bind-over, conda env `testbed`, `swe_exec_v2.py:94-98,:116`); the 47 gate-broken instances (2 images); no SWE-specific isolation flags (`swe_exec_v2.py:103,:127`).

UNKNOWN (need the images or the original bundles): pull date / registry timestamp (manifest has none), internal Python/pytest/git/tar versions, presence of all 751 `origin/<iid>` branches, per-repo pytest config (doctest), apptainer version and tmpfs size on the target cluster, whether `--net --network=none` is permitted unprivileged, and which 15 of the 19 overlap the "kit's 90 images" (`ENVIRONMENT.md:98`; the kit list is absent). R2E: 120 images are listed only in `images_t15_code_r2e.txt`, none in the manifest — excluded by design.

---

## (d) Repo-level train/val/test splits

RESOLVABLE: repo ≡ image ≡ single base commit (748/751 ids embed it; 3 `Knio__dominate.*.pr_*`); current val is 162 rows with 10 of 19 SWE repos also in train (val SWE ids recomputed; e.g. `jaraco__inflect.c079a96a.func_basic__cey00xv0` — one of the 47 unsolvable instances is in val); unsolvable instances concentrate in 2 repos (inflect 40/40, python-string-similarity 7/40) so a held-out set must be chosen with that in mind; within-repo structure (91 identical-F2P groups / 262 rows, 7 tenacity near-dups) is preserved by any repo-level split; `variant_type` ↔ `context_bucket` is 1:1 (swe_32k/32768 351, swe_64k/65536 263, swe_128k/131072 137) and each instance has exactly one variant — since the prompt builder (`build/build_rl_code.py`, `README.md:145-147`) is missing, a re-split can only re-partition existing rows, not regenerate snapshots. Unittest track has no repo; the only grouping keys are the id-prefix family and the duplicate groups already found (13 identical prompts, 276 ext↔core identical test sets, 1 train→val identical prompt).

UNKNOWN: the original split rule/seed (grep of `README.md`, `HANDOFF.md`, `docs/*.md` finds only the row counts, `HANDOFF.md:86`, `README.md:72`); whether a "test" split was ever intended (`extra_info.split` ∈ {train, validation} only); whether the SWE-bench/HumanEval-contamination claim (`README.md:137`) was checked; upstream problem-family keys for `kexaone_pool` rows.

---

## (e) `docs/source_inventory.md` and `docs/rusca_reverse_engineering.md`

- Inventory: `completeness/inventory.tsv` gives bytes/lines/sha256 for all 47 files; add mtimes (rl_code_v1 uniformly `2026-09-02 00:00:00`, t01 bundle `2026-08-28 17:58–18:05` — from math_rubric), the referenced-but-missing list from algo §5 **with two corrections** (`harness/math_fixture.py` exists; the three `.tar.gz` names are not referenced anywhere in the tree), and the `__pycache__` note. Provenance of each directory (which archive, who built it, verl fork base version) is UNKNOWN — no manifest or hash file ships in either bundle.
- RUSCA doc: needs B1 (stock-0.9.0 hook points), B2 (open formulas), the paper equations (already in `ruscarl_v7.txt`), the code-profile rank/points table (with `complexity`=1.0), rank-0 hint examples, and the explicit statement that local RUSCA = scaffold-and-decay only (rule reward; `T/t01_math_reward.py:11-12`, `MATH_REWARD.md:116-118`).

---

## Contradictions between the five reports

1. **Test visibility.** reward_code additional #12: sample.jsonl prompts "contain only the problem/issue statement … attacks that need test knowledge must be learned rather than read". harness_env §5 shows sample.jsonl SWE rows are 912-char *truncated* prompts, and dataset_audit shows the parquet SWE prompts embed a repository snapshot with the F2P test files in 747/751 rows. For the training data the reward_code inference is wrong.
2. **`rollout.custom` on 0.9.0.** algo_evidence correction #4 says no such key exists upstream; `V/verl/workers/config/rollout.py:233-234` defines `RolloutConfig.custom`. (The YAML indeed lacks it, hence `+`.)
3. **`compute_score_dict` wiring.** reward_code §8.14 marks it UNKNOWN; algo_evidence/math_rubric cite the t01 README using it. Resolved: upstream handles dict returns (A3.1); the unresolved part is only row dropping.
4. **Harness determinism wording.** math_rubric: "harness accepts 1 of 2 runs agreeing"; harness_env: "2 of 5 rows identical". Code is row-based (`S/harness/t15_code_harness.py:104-109`); the docstring "2회 중 1회 일치" (`:5`) is what math_rubric echoed.
5. **`complexity` points.** math_rubric report body 1.5 vs its own correction 1.0; algo_evidence gives no points. Use 1.0.
6. **P2P truncation point.** harness_env correction ("truncation is applied after `_clean_ids`") vs reward_code ("judge caps the raw list before cleaning"). Both are per-file correct (`swe_exec_v2.py:78` vs `t15_code_judge.py:177`); dataset_audit shows the difference is moot for shipped SWE data (0 ids without `::`). Docs should say "differs in code, identical on shipped data".
7. **`build/math_fixture.py`.** Listed as missing by algo_evidence §5; math_rubric additional #3 shows it exists at `S/harness/math_fixture.py`.
8. **Concurrency knobs.** `S/verl_example.sh:71-73` and harness_env step 15 present `T15_CODE_CONCURRENCY`/`T15_CODE_SAMPLE_TIMEOUT` as the throttle; reward_code proves only unwired `async_wrap.py` reads them. On 0.9.0 the effective throttle is `reward.num_workers` × executor threads (A3.4).
9. **`T15_DIR` base dispatcher.** reward_code: "permission-denied on this host"; harness_env/algo: "missing/external". Inventory should record EACCES, existence unknown.
10. **Inflect gate mechanism.** dataset_audit body ("P2P sorted, inflect ids fill the first 30") vs its own correction (not sorted; ~7 of first 30). Docs must use the corrected mechanism (`inflect/__init__.py` appears in P2P[:30] for 40/40, in F2P for 11/40).
11. **Unittest sandbox status.** harness_env §4.1 (wrapper fails on every call due to env scrubbing) and reward_code additional #6 (`verl_example.sh:11` defaults to host `python3`) are not contradictory but must be stated together: as shipped the unittest track is either unsandboxed (default) or non-functional (wrapper), never isolated.
12. **Type contract.** "float·int만" (`T/t01_math_reward.py:32`), "float/str" (`S/docs/REWARD_DESIGN.md:230`), "float/int/str/bool" (`S/reward/t15_code_reward.py:11`) — flagged by math_rubric and algo_evidence; the dispatcher's `_coerce` (`t15_reward_dispatch.py:104-109`) is the operative rule.