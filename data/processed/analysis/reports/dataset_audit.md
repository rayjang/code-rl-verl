# Audit of `rl_code_v1/data` (index JSONL + parquet)

Source root: `/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/` (read-only). Python: `/scratch/r919a03/.conda/envs/py312/bin/python` (pyarrow 23.0.0, pandas 3.0.0 — both import fine; the matplotlib `.pth` warning on startup is harmless).

**Outputs written** (all under `/scratch/r919a03/code_verl_test/data/processed/analysis/`):
- `dataset_audit.json` — full JSON summary (sections 1–7; every number below is in it under the key named in brackets).
- `instances_t15_code_swesmith.csv` (751 rows), `instances_t15_code_unittest.csv` (5,927), `instances_t15_code_unittest_ext.csv` (16,464), `instances_t15_code_r2e.csv` (120) — columns exactly `instance_id, repo_or_image, data_source, n_f2p, n_p2p, p_hat, difficulty_band, subset, has_gold_patch, has_buggy_files, prompt_len_chars, harness_kind, language`. `prompt_len_chars` = total characters of all parquet chat messages (R2E has no parquet row → blank; its `language` is also blank because `lang` exists only in parquet/unittest-learnable). `repo_or_image` = `repo` for SWE/R2E and parquet `extra_info.image_name` (`t15_unittest.sif`) for unittest.
- `example_prompt_swe.txt` (full 75,400-char SWE prompt), `example_prompt_unittest.txt`, `example_prompt_unittest_{function,pytest,stdio}.txt`.
- Scripts: `audit_index.py`, `audit_parquet.py`, `audit_dupes.py`, `probe_swe_prompt.py`, `probe_ut_names.py`, `probe_followup.py`, `probe_extra.py`, `merge_audit.py`; intermediate `_*.json`.

Token counts are **estimates = chars/3.5**; no tokenizer was run (tokenizer availability check hung; calibration UNKNOWN).

---

## 1. Index files — rows, fields, uniqueness, cross-file duplicates

| file | rows | instance_id unique | full↔learnable |
|---|--:|---|---|
| `index/t15_code_swesmith.{full,learnable}.jsonl` | 751 / 751 | yes | same id set, same order |
| `index/t15_code_unittest.{full,learnable}.jsonl` | 5,927 / 5,927 | yes | same set/order |
| `index/t15_code_unittest_ext.{full,learnable}.jsonl` | 16,464 / 16,464 | yes | same set/order |
| `index/t15_code_r2e.{full,learnable}.jsonl` | 120 / 120 | yes | same set/order |

Cross-file `instance_id` overlap: **0** for all 6 file pairs [`section1_index_files.cross_file_instance_id_overlap`]. Row counts match `build_report.json:2-6` and `README.md:65-68`.

**Field sets** (type, % non-null / % non-empty) [`section1_index_files.*.fields`]:

*SWE & R2E `.full`* (11 fields, all `str` except the two lists): `instance_id`, `problem_statement`, `problem_statement_ko`, `gold_patch`, `patch_direction`, `image_name`, `repo`, `exec_backend`, `buggy_files` (JSON-encoded dict as str) — 100% non-null and non-empty; `FAIL_TO_PASS` list 100%/100%; `PASS_TO_PASS` list 100% non-null, non-empty 99.87% (SWE: 1 empty) / **0%** (R2E: all empty).

*SWE & R2E `.learnable`* (22 fields, 100% non-null): `instance_id, repo, image_name, sif, exec_backend, p_hat (float), p_hat_source, difficulty_0_10 (int), difficulty_band, difficulty_model, judge_difficulty, judge_verdict, quality (dict), n_f2p (int), n_p2p (int), context_bucket (int), num_patched_files (int), track, data_source, ability, context_mode, subset`.

*Unittest `.full`* (9 fields): `instance_id, statement, harness, tests (list), time_limit_s (float), memory_mb (int)` 100%; `instruction` str 100% non-null but **0% non-empty** (always `""`); `entry_point` str/None — non-null 36.09% (core) / 44.84% (ext); `reference_solution` str 100% non-null, non-empty **78.29% (core)** / 100% (ext).

*Unittest `.learnable`* (20 fields): `instance_id, exec_backend, harness, lang, p_hat_source, difficulty_band, n_tests (int), has_reference (bool), time_limit_s, memory_mb, track, data_source, ability, context_mode, upstream, subset` 100%; `entry_point` as above; `p_hat` float 100% (core) / **None 100% (ext)**; `difficulty_0_10` int 100% / None; `difficulty_model` str 100% / None.

The README's claim that duplicate ids with differing test sets were removed (`README.md:111-114`) is consistent: no duplicate ids remain.

## 2. SWE track (`t15_code_swesmith.full.jsonl`, 751 rows) [`section2_swe`]

- **Repos / images**: 19 distinct `repo` (`swesmith/<owner>__<name>.<8hex>`), 19 distinct `image_name` (`jyangballin/swesmith.x86_64.…`), 1:1. 40 instances per repo except `cantools` 32 and `bottle` 39 [`instances_per_repo`]. All 19 images are in `images_manifest.json` (`verified: 19, total: 19`, `images_manifest.json:137-138`) and `images_t15_code_swesmith.txt`; learnable `sif` basename == image basename + `.sif` (751/751) but the `sif` paths are absolute to the origin cluster (`/scratch/rl/docker-env/swe_smith/...`, `HANDOFF.md:59-62`).
- **F2P / P2P counts** (`len(FAIL_TO_PASS)` / `len(PASS_TO_PASS)`): F2P min 1 · median 5 · p90 48 · max 2,732 (mean 19.4); P2P min 0 · median 197 · p90 2,093 · max 5,058. **0 instances with 0 F2P; 1 with 0 P2P** (`Knio__dominate.9082227e.pr_187`). learnable `n_f2p`/`n_p2p` equal the list lengths in 751/751. **660/751 have >30 P2P**, but the judge only checks the first 30 (`reward/swe_exec_v2.py:78`, `reward/t15_code_judge.py:177`), so most regressions are unobservable.
- **gold_patch**: 751/751 non-empty, **751/751 start with `diff --git`** (0 malformed), no `index` lines, length median 1,491 / max 22,109 chars; touches 1 file (627), 2 (119), 3 (5) — equals learnable `num_patched_files` exactly; gold paths ⊆ `buggy_files` keys in 751/751. `patch_direction` = `fix` ×751 (fix direction, apply with `reverse=False`: `README.md:126-128`, `docs/ENVIRONMENT.md:130-139`, `reward/t15_code_judge.py:12-15`).
- **Gold vs the judge's test-file gate — 47 instances (6.3%) would score 0 with their own gold patch.** `t15_code_judge.touches_tests()` (`reward/t15_code_judge.py:87-98`) rejects any patch touching a file named by F2P/P2P[:30] ids or matching `_TESTISH` (`:51-52`); the judge returns `patch_touches_tests` → `state=invalid` → score 0.0 (`:176-181`, `:107-108`). (a) **all 40 `jaraco__inflect` instances**: gold edits `inflect/__init__.py`, and F2P/P2P contain doctest ids `inflect/__init__.py::inflect.engine.compare` (16 F2P ids; P2P is sorted so `inflect/...` ids fill the first 30) [`gold_vs_judge_test_gate`, `inflect_check`]; (b) **7 `luozhouyang__python-string-similarity`** instances whose gold edits `strsimpy/*_test.py` (bug injected in a test-named file; matches `_test\.py$`). This contradicts `README.md:13` ("every instance's gold passes its own tests"); `HANDOFF.md:196-199` admits the SWE exec path was never run with containers.
- **buggy_files**: JSON dict parses in 751/751; 1–3 files; total chars median 11,740 · p90 103,319 · max 179,701; 88 instances >105k chars.
- **base commit / branch**: **no** `base_commit`, `branch`, `sha` or `test_patch` field in either file [`base_commit_like_fields_present=[]`]. The buggy checkout is `git archive origin/<instance_id>` inside the repo image, with F2P/P2P test files restored from `main` (`reward/swe_exec_v2.py:98-105`; rule stated in `docs/ENVIRONMENT.md:99-107`). The 8-hex commit is embedded in `instance_id` = `<owner>__<repo>.<commit>.<bug_kind>__<hash>`; it matches the image tag and `repo` field in 748/751 (the 3 `Knio__dominate.9082227e.pr_{166,184,187}` ids have a `pr_N` suffix instead). Bug kinds: combine_file 393, func_basic 160, combine_module 123, func_pm_ctrl_shuffle 23, func_pm_ctrl_invert_if 11, func_pm_remove_assign 10, func_pm_class_rm_funcs 9, others ≤4, lm_rewrite 3.
- **problem_statement**: length min 522 · median 1,200 · p90 1,760 · max 2,811 chars; 0 empty; 1 exact-duplicate pair. `problem_statement_ko` identical to EN in 467 rows and contains Hangul in 284 (= parquet `lang=ko` 284).
- **p_hat**: values {0.4: 276, 0.6: 207, 0.75: 159, 0.25: 109}; `p_hat_source` = `judge_label_mapped` ×751; `difficulty_model` = `code_rl_judge_v1`. It is a **deterministic map of `judge_difficulty`**: trivial→0.75/d=2, easy→0.6/4, medium→0.4/6, hard→0.25/8 [`judge_difficulty_x_p_hat`], so `difficulty_band=learnable` for 751/751 by construction (`README.md:130-131` calls it an estimate; `harness/measure_phat.py:3-6,75-78` replaces it).
- **quality** dict fields: `artifact_leak` {none 561, blatant 177, mild 13}; `issue_quality` {0: 669, 1: 81, 2: 1}; `scope_match` {2: 354, 0: 271, 1: 116, 3: 10}; `test_alignment` {0: 337, 1: 174, 2: 172, "unknown": 68}; `ko_translation` {null 467, 0: 275, 1: 5, 2: 4} (null iff `problem_statement_ko == problem_statement`, 751/751).
- **judge_verdict**: `drop` 430, `keep` 319, `fix` 2. **Semantics are UNKNOWN** — no definition of `judge_verdict`/`quality` anywhere in README, HANDOFF, docs/, reward/, harness/, env/ (grep). Observed correlations only: all 177 `artifact_leak=blatant` rows are `drop`; all 364 rows with `scope_match∈{2,3}` are `drop`; `keep` occurs only with `scope_match∈{0,1}` [`judge_verdict_crosstabs`]. **`drop` rows are not excluded from training**: 421 are in `core_train` and 9 in `core_val` (all 430) [`section5_parquet.per_file.*.judge_verdict_of_swe_rows`].
- Other constants: `context_bucket` {32768: 351, 65536: 263, 131072: 137}; `track=t15_code_longctx`, `data_source=t15_repo_patch`, `ability=swe_patch_longctx`, `context_mode=multi_file_long_assembly`, `subset=core`, `exec_backend=swe_smith`.

## 3. Unittest tracks [`section3_unittest`]

| | core (`t15_code_unittest`) | ext (`t15_code_unittest_ext`) |
|---|---|---|
| harness | function 2,628 · pytest 2,012 · stdio 1,287 | function 9,902 · pytest 6,562 (no stdio) |
| upstream | opencodeinstruct 2,501 (function) · kodcode 2,012 (pytest) · rstar-coder 1,287 (stdio) · ko-native 127 (function) | opencodeinstruct 9,082 · kodcode 6,562 · ko-native 820 |
| lang | en 5,800 · ko 127 | en 15,644 · ko 820 |
| reference_solution non-empty | 4,640 (78.3%) = `has_reference`; the 1,287 missing equal the stdio count | 16,464 (100%) |
| p_hat | 100% measured: `measured_pass_at_k(n=2,k=8)` 4,824 · `(n=2,k=16)` 636 · `(n=1,k=4)` 419 · `(n=1,k=8)` 48; values {0.25: 2,459, 0.5: 2,200, 0.75: 1,048, 0.375: 182, 0.625: 38}; `difficulty_model=kexaone_passk_v1` | `p_hat=null`, `p_hat_source=unmeasured` ×16,464 |
| difficulty_band | learnable ×5,927 (all p̂ in [0.2,0.8]) | unmeasured ×16,464 |
| entry_point non-null | function 127 · pytest 2,012 · stdio 0 | function 820 · pytest 6,562 |
| time_limit_s / memory_mb | 10.0 (4,640) / 15.0 (1,287); 512 | 10.0; 512 |

- Harness semantics are in `reward/unittest_exec.py:5-12` (function = per-assertion subprocess; pytest = file written as `test_i.py` importing `solution`; stdio = stdin/stdout pairs). Test item keys: function/pytest `{assertion, kind}`, stdio `{kind, stdin, stdout}`.
- **`n_tests` semantics differ by harness**: for `function`/`stdio`, `n_tests == len(tests)`; for `pytest`, `tests` always has exactly **1 item** (a whole pytest file) and `n_tests` = number of `def test_` functions (median 6, range 3–13) — verified 2,012/2,012 and 6,562/6,562 [`n_tests_semantics`]. `len(tests)` therefore under-counts pytest instances (all 8,574 "mismatches" are pytest rows).
- Tests per instance (`n_tests`): function median 9 (3–10) core / 10 (3–10) ext; stdio median 12 (3–12); pytest median 6. 0 instances with empty tests.
- Semantics of `n=2,k=8` in `p_hat_source` are UNKNOWN (not defined in the bundle). Observed quantisation: k=8 rows only take {0.25, 0.5, 0.75}; 0.375/0.625 only appear with k=16 or n=1,k=8 [`p_hat_source_x_p_hat_core`].
- **The prompt often does not name the function the tests require.** Parquet user message == `statement` verbatim in 22,391/22,391 rows, and `entry_point` is absent from the prompt in **7,968 of 9,521** rows that have one. Name probe [`function_name_in_statement_probe`]: core pytest 1,696/2,012 (84%) statements contain none of the names the test file imports from `solution`; core function 1,232/2,628 (47%) don't contain the called name; ext pytest 5,484/6,562, ext function 3,533/9,902. Example `kodcode-a154fafde017`: statement never mentions `min_penalty`, tests are `from solution import min_penalty` [`pytest_example`]. The rubric "Define exactly these names: X" exists in `extra_info.rubrics` (9,521 rows) but rubrics are metadata only (all tags `reward=false`, `judge=false`) and are not in the prompt text.

## 4. R2E track (`t15_code_r2e.*`, 120 rows) — exclusion confirmed [`section4_r2e`]

- No `test_patch` key in full or learnable records (`test_patch_in_full_keys=False`), while the executor's gym path applies `inst["test_patch"]` (`reward/swe_exec_v2.py:88,112`); documented in `docs/ENVIRONMENT.md:119-124`, `README.md:134-135`.
- Additionally: F2P ids are unittest-style `HelpersTests.test_basic_auth` — **0/6,842 contain `::`**, so `_clean_ids` (`reward/swe_exec_v2.py:33-44`) would drop all of them → `no_valid_f2p` → `err_kind=infra_data` (`t15_code_judge.py:147`); `PASS_TO_PASS` empty for 120/120; `exec_backend=r2e_gym`; 120 distinct images `namanjain12/aiohttp_final:<sha>` (1 repo `aiohttp`) listed in `images_t15_code_r2e.txt` but **0/120 in `images_manifest.json`**; not present in any parquet (`index_rows_not_in_parquet = {t15_code_r2e: 120}`). Gold patches are well-formed (120/120 `diff --git`); F2P median 40 (4–232); `judge_verdict` keep 106 / drop 14; p̂ same judge map.

## 5. Parquet files [`section5_parquet`]

**Schema** (identical across the 3 files; `parquet-cpp-arrow 25.0.1`; row groups 102/3/258):
`data_source: string`; `prompt: list<struct<role: string, content: string>>`; `ability: string`; `reward_model: struct<ground_truth: string, style: string>`; `extra_info: struct<index, split, task_tag, rubric_profile, rubrics: list<struct<criterion: string, points: double, tags: struct<judge: bool, inject: bool, scaffold_rank: int64, scaffold_kind: string, verify: string, reward: bool>>>, variant_type, instance_id, exec_backend, harness, p_hat: double, p_hat_source, difficulty_0_10: int64, difficulty_band, n_f2p: int64, n_p2p: int64, n_tests: int64, context_bucket: int64, lang, image_name, repo>`; `_source_meta: struct<dataset: string, variant_type: string>`.

| file | rows | data_source | variant_type | split |
|---|--:|---|---|---|
| `t15_code_rl_core_train.parquet` | 6,516 | unittest 5,781 · repo_patch 735 | ut_function 2,563 · ut_pytest 1,963 · ut_stdio 1,255 · swe_32k 344 · swe_64k 258 · swe_128k 133 | train |
| `t15_code_rl_core_val.parquet` | 162 | unittest 146 · repo_patch 16 | ut_function 65 · ut_pytest 49 · ut_stdio 32 · swe_32k 7 · swe_64k 5 · swe_128k 4 | validation |
| `t15_code_rl_extended_train.parquet` | 16,464 | unittest 16,464 | ut_function 9,902 · ut_pytest 6,562 | train |

Counts match `build_report.json:12-16` and `HANDOFF.md:85-87`. `reward_model.style = rule` in all rows; `ability` = `code_impl_unittest` / `swe_patch_longctx`; `task_tag=rubric_profile=code`; `_source_meta.dataset` = `kexaone_pool` (core UT), `swe_smith`, `kexaone_pool_ext`. For unittest rows `extra_info.image_name = "t15_unittest.sif"`, `repo = ""`, `n_f2p = n_p2p = 0` and the test count is in `n_tests`. Rubrics: 5–6 per row, all `reward=false`, `judge=false`, `inject=true`; SWE rubric #5 says "Reply with one unified diff inside a ```diff block."

**Joins**: `extra_info.instance_id == reward_model.ground_truth == extra_info.index` in 100% of rows; reward uses `extra_info.instance_id` falling back to `ground_truth` (`reward/t15_code_reward.py:108`, `HANDOFF.md:102-104`). Every parquet row joins to an index row (core_train → swesmith 735 + unittest 5,781; val → 16 + 146; ext → unittest_ext 16,464); **0 missing joins**; all `extra_info` fields (p_hat, band, n_f2p, n_p2p, n_tests, harness, lang, image_name, repo, context_bucket …) equal the learnable index values (0 mismatches). Reverse: only the 120 R2E index rows are absent from parquet. Unittest rows are looked up in `t15_code_unittest*.full.jsonl` via glob (`t15_code_reward.py:63`), SWE rows in `t15_code_swesmith*.{learnable,full}.jsonl` + `t15_code_r2e*` (`t15_code_judge.py:65-74`).

**Prompt format**: every row is `[system, user]` (2 messages), 0 empty messages, exactly one system-prompt variant per track.

*Unittest example (`kodcode-8bf4ec80aa26`, ut_pytest, 729 chars), verbatim:*
```
[system] You are an expert programmer. Solve the problem and reply with a single ```python code block containing the complete solution.
[user] A warehouse manager is organizing boxes into stacks. The warehouse has `n` stacks, numbered from `0` to `n-1`. You are given a list of box placements `placements`, where `placements[i] = [stacki, weighti]` represents placing a box on stack `stacki` with weight `weighti`. A stack is identified as **balanced** if the sum of weights in that stack is a multiple of `k`, a given integer. Determine the minimum total weight that must be added to any of the stacks to ensure that all stacks are balanced.

Return _an integer_ `min_weight`_, the minimum total weight that must be added to balance all stacks_.
```
→ asks for **one ```python code block**; the extractor takes the last python fence (`reward/unittest_exec.py:30-40`). Note the required function name is not stated (see §3).

*SWE example (`luozhouyang__python-string-similarity.115acaac.func_pm_class_rm_funcs__hv4o2all`, swe_32k, 75,400 chars — shortest SWE prompt; full text in `example_prompt_swe.txt`). System message (805 chars, verbatim):*
```
You are an expert software engineer. You are given a GitHub issue and a snapshot of the repository the issue belongs to. Most files in the snapshot are unrelated to the issue; first locate the code that causes the problem, then fix it.

Finish your reply with your final answer in exactly this format — one or more edit blocks:

<solution>
### path/to/file.py
<<<<<<< SEARCH
exact lines copied from the current file
=======
replacement lines
>>>>>>> REPLACE
</solution>

Rules for edit blocks:
- The SEARCH text must match the current file content exactly (including indentation).
- Keep each SEARCH section minimal but unambiguous.
- Use one block per contiguous change; multiple blocks are allowed, including for the same file.
- Only edit files shown in the repository snapshot. Do not edit test files.
```
*User message (74,595 chars):* `# Issue` + the issue text (Korean `problem_statement_ko` for this row) → `# Repository snapshot\nFiles included (35):` + fenced file list → `[FILE] <path>` + fenced contents for each of the 35 files (bodies elided here) → `# Task` tail (verbatim):
```
위 이슈를 저장소 파일을 수정해 해결하세요. 답은 ```diff 코드블록 안에 unified diff
하나로 작성합니다. 경로는 저장소 루트 기준(`--- a/<경로>` / `+++ b/<경로>`)으로 쓰고,
테스트 파일은 수정하지 마세요.
```
(English rows: "Fix the issue by editing the repository files. Reply with a single unified diff inside a ```diff code block. Use paths relative to the repository root (`--- a/<path>` / `+++ b/<path>`) … do not modify test files.")
→ **The system prompt demands `<solution>` SEARCH/REPLACE blocks in 751/751 SWE rows while the user tail demands a single unified diff in a ```diff block in 751/751 rows** [`section2_swe.prompt_probe`]. The reward's extractor accepts both (`reward/patch_extract.py:12-17`; `docs/REWARD_DESIGN.md:41-57` says the prompt lineage is SEARCH/REPLACE). Other prompt facts: EN issue text for `lang=en` (467) and KO text + KO tail for `lang=ko` (284); snapshot lists 5–98 files (median 22); gold-patched files are in the snapshot in 751/751; **the F2P test files are shown in the snapshot in 747/751** and 750/751 snapshots contain some test file (model can read the failing tests); `buggy_files` contents equal the snapshot contents (880/880 files); F2P test names appear in the issue text in 30 rows and gold file paths in 28.

**Prompt length (chars; ≈tokens = chars/3.5)**:
- core_train all rows: min 222 · median 766 · p75 1,046 · p90 90,728 · p99 458,702 · max 562,282.
- unittest rows: median 729 (≈208 tok), max 3,984 (core); ext median 684, max 2,511.
- SWE rows: min 75,400 · median 137,979 · p90 440,321 · max 562,282 (≈21.5k / 39.4k / 125.8k / 160.7k tok); by variant median swe_32k 99,911 (≈28.5k), swe_64k 230,089 (≈65.7k), swe_128k 449,312 (≈128k).
- **> 30k est. tokens: 550 core_train rows (swe_64k 258, swe_32k 159, swe_128k 133) + 10 val**; > 32,768: 482 train + 9 val. `verl_example.sh:38-40` sets `data.max_prompt_length=32768` with `filter_overlong_prompts=True`, so ≈491 of 751 SWE rows (all 64k/128k variants + 91 of 351 swe_32k, tokenizer-dependent) would be dropped at train time.

**Split logic**: val = 162 rows = 2.43% of core (2.1% of SWE, 2.5% of unittest), `split` field `validation`. `instance_id` overlap train∩val = train∩ext = val∩ext = 0. **Val is not repo-disjoint**: all 10 SWE repos in val also appear in train [`split.swe_repo_overlap_train_val`]. One val unittest row (`opencodeinstruct-355ff4c96430`) has a prompt byte-identical to train row `opencodeinstruct-2da3f67cca30` (and to two ext rows) [`val_rows_with_user_msg_in_train`]. Splitting rule beyond this is not documented (UNKNOWN; not in README/HANDOFF).

## 6. Near-duplicates [`section6_near_duplicates`]

- **SWE** (grouped by repo, 14,497 within-repo pairs; `difflib.SequenceMatcher(autojunk=False)` on `problem_statement`, real `ratio()` computed for the 111 pairs with `quick_ratio>0.9`; plus 5-word shingle Jaccard): **7 pairs with ratio > 0.9** (all in `jd__tenacity`, incl. one identical pair `combine_module__jua0momz` / `combine_module__xor0ajnm`, ratio 1.0); Jaccard > 0.9: 1 pair; > 0.5: 15 pairs. Exact-duplicate `problem_statement`: 1 group; duplicate `gold_patch`: 0; **identical F2P sets: 91 groups / 262 rows** (different injected bugs sharing the same failing tests).
- **Unittest** (whitespace-normalised): core — duplicate statements 7 groups/14 rows, duplicate reference solutions 5/11, duplicate test lists 52/167; ext — statements 5/11, references 20/41, test lists 250/701; cross core↔ext: 6 ext statements, 5 references and **276 ext test-sets** identical to a core row. Parquet-level byte-identical prompts: 13 groups (4 within core_train, 5 spanning core_train↔ext, 4 within ext, 1 spanning train/val/ext); most differ in tests/reference, one pair (`opencodeinstruct-ca832f659892`/`-34dd8517835b`) shares tests too [`identical_prompt_groups_detail`].

## 7. Invalid / suspicious rows [`section7_suspicious_rows`]

- Empty prompts: 0 (all three parquets). Empty `statement`/`problem_statement`: 0. Empty test lists / 0 F2P: 0. Malformed gold patches (not starting `diff --git`/`--- `): 0 (SWE and R2E).
- Prompts > 30k est. tokens: 560 (550 core_train, 10 val), all SWE; > 32,768: 491.
- Images not in `images_manifest.json`: SWE 0/751; R2E 120/120 (manifest covers only the 19 SWE-smith images).
- Gold patches rejected by the judge's own test-file gate: **47** (40 inflect + 7 python-string-similarity) → reward ceiling 0 unless the gate is fixed.
- SWE instances whose P2P is silently truncated to 30 by the judge: 660/751.
- `judge_verdict=drop` rows kept in training: 430 (semantics UNKNOWN).
- Unittest rows whose prompt never states the `entry_point`: 7,968/9,521 (plus function-harness rows without an entry point where the called name is absent: 1,232 core / 3,533 ext).
- Contradictory output-format instructions in all 751 SWE prompts (SEARCH/REPLACE vs ```diff).
- 1 SWE instance with 0 P2P (`Knio__dominate.9082227e.pr_187`); 13 groups of byte-identical prompts across parquets, one of which leaks train→val.
- `sif` paths in learnable SWE/R2E files are origin-cluster absolute paths (all would be `sif 없음` → `infra_env` until retargeted, `HANDOFF.md:59-62`).

## 8. What this means for reward/verifier work (summary)

1. The unittest track (22,391 rows, 96.8%) is structurally clean (all joins, gold present, tests non-empty) but the **prompt frequently omits the function name the hidden tests import**, so pass/fail partly measures name-guessing; `n_tests` for pytest counts test functions while `tests` holds one file.
2. The SWE track has 47/751 instances whose gold cannot score under the shipped judge (doctest ids and `*_test.py` sources hit the anti-cheat gate), a contradictory output-format spec, F2P tests visible in the prompt, judge-estimated (not measured) p̂, `drop`-verdict rows included, no repo-disjoint validation, and ≈2/3 of prompts above a 32k token budget.
3. R2E is unusable as shipped for four independent reasons (no `test_patch`, `Class.test` ids, empty P2P, images outside the manifest).

## key_facts
[
 {
  "claim": "Index row counts: swesmith 751, unittest 5,927, unittest_ext 16,464, r2e 120; instance_id unique within each file and 0 overlap across files; full/learnable have identical id sets and order",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/dataset_audit.json:section1_index_files (files under sources/rl_code_v1/data/index/*.jsonl); counts also in sources/rl_code_v1/build_report.json:2-6"
 },
 {
  "claim": "SWE track has 19 repos = 19 images (1:1), 40 instances per repo except cantools 32 and bottle 39; all 19 images are in images_manifest.json",
  "evidence": "sources/rl_code_v1/data/index/images_manifest.json:137-138; dataset_audit.json:section2_swe.instances_per_repo, images_not_in_manifest=[]"
 },
 {
  "claim": "SWE F2P count min 1 / median 5 / p90 48 / max 2,732; P2P min 0 / median 197 / p90 2,093 / max 5,058; 0 instances with 0 F2P, 1 with 0 P2P (Knio__dominate.9082227e.pr_187); 660/751 have >30 P2P while the judge checks only the first 30",
  "evidence": "dataset_audit.json:section2_swe.f2p_count_dist, p2p_count_dist, zero_p2p_instances, p2p_gt30_instances; sources/rl_code_v1/reward/swe_exec_v2.py:78; sources/rl_code_v1/reward/t15_code_judge.py:177"
 },
 {
  "claim": "All 751 SWE and 120 R2E gold patches start with 'diff --git'; patch_direction is 'fix' for all (apply with reverse=False)",
  "evidence": "dataset_audit.json:section2_swe.gold_patch_starts_diff_git=751, patch_direction_values; sources/rl_code_v1/reward/t15_code_judge.py:12-15; sources/rl_code_v1/README.md:126-128"
 },
 {
  "claim": "47 SWE gold patches (all 40 jaraco__inflect + 7 python-string-similarity) touch a path that the judge's touches_tests() gate rejects (doctest ids in inflect/__init__.py; strsimpy/*_test.py), so their gold would score 0 under the shipped judge",
  "evidence": "sources/rl_code_v1/reward/t15_code_judge.py:51-52,87-98,107-108,176-181; dataset_audit.json:section2_swe.gold_vs_judge_test_gate, inflect_check; contradicts sources/rl_code_v1/README.md:13; SWE exec path unverified per sources/rl_code_v1/HANDOFF.md:196-199"
 },
 {
  "claim": "No base_commit/branch/test_patch field exists in SWE or R2E records; the buggy state is git branch origin/<instance_id> with test files restored from main, and the commit is the 8-hex suffix embedded in instance_id/image tag/repo (748/751 parse; 3 pr_* ids differ)",
  "evidence": "sources/rl_code_v1/reward/swe_exec_v2.py:98-105; sources/rl_code_v1/docs/ENVIRONMENT.md:99-107; dataset_audit.json:section2_swe.base_commit_like_fields_present, instance_id_parse"
 },
 {
  "claim": "SWE p_hat is a deterministic map of judge_difficulty (trivial 0.75, easy 0.6, medium 0.4, hard 0.25), p_hat_source=judge_label_mapped for 751/751, hence difficulty_band=learnable for all by construction",
  "evidence": "dataset_audit.json:section2_swe.judge_difficulty_x_p_hat, p_hat_source_values, difficulty_band_values; sources/rl_code_v1/README.md:130-131; sources/rl_code_v1/harness/measure_phat.py:3-6,75-78"
 },
 {
  "claim": "judge_verdict values: drop 430, keep 319, fix 2; semantics undocumented (UNKNOWN); all artifact_leak=blatant (177) and all scope_match in {2,3} (364) are 'drop'; all 430 drop rows are included in core_train (421) and core_val (9)",
  "evidence": "dataset_audit.json:section2_swe.judge_verdict_values, judge_verdict_crosstabs, section5_parquet.per_file.t15_code_rl_core_train.judge_verdict_of_swe_rows; grep of README.md/HANDOFF.md/docs/reward/harness/env finds no definition"
 },
 {
  "claim": "quality dict fields and distributions: artifact_leak {none 561, blatant 177, mild 13}, issue_quality {0:669,1:81,2:1}, scope_match {2:354,0:271,1:116,3:10}, test_alignment {0:337,1:174,2:172,unknown:68}, ko_translation {null 467,0:275,1:5,2:4}",
  "evidence": "dataset_audit.json:section2_swe.quality_value_dist (from sources/rl_code_v1/data/index/t15_code_swesmith.learnable.jsonl)"
 },
 {
  "claim": "Unittest harness kinds: core function 2,628 / pytest 2,012 / stdio 1,287; ext function 9,902 / pytest 6,562; upstream opencodeinstruct, kodcode, rstar-coder, ko-native; lang en/ko 5,800/127 (core) and 15,644/820 (ext)",
  "evidence": "dataset_audit.json:section3_unittest.core.harness_values, upstream_x_harness, lang_values and .ext.*; sources/rl_code_v1/reward/unittest_exec.py:5-12; sources/rl_code_v1/README.md:49-52"
 },
 {
  "claim": "For pytest-harness rows the tests list always holds exactly 1 item (a whole pytest file) while learnable n_tests counts 'def test_' functions (median 6); for function/stdio n_tests == len(tests)",
  "evidence": "dataset_audit.json:section3_unittest.n_tests_semantics, core.n_tests_dist_by_harness, core.pytest_test_functions_per_instance_dist; sources/rl_code_v1/reward/unittest_exec.py:96-104"
 },
 {
  "claim": "Core unittest p_hat is 100% measured (sources measured_pass_at_k n=2,k=8: 4,824; n=2,k=16: 636; n=1,k=4: 419; n=1,k=8: 48; values 0.25/0.5/0.75/0.375/0.625, all in [0.2,0.8]); ext has p_hat=null, difficulty_band=unmeasured for all 16,464",
  "evidence": "dataset_audit.json:section3_unittest.core.p_hat_source_values, p_hat_values, p_hat_source_x_p_hat_core; .ext.p_hat_nonnull=0; sources/rl_code_v1/README.md:132-133"
 },
 {
  "claim": "Core reference_solution is non-empty in 4,640/5,927 (78.3%) rows, equal to has_reference; the 1,287 missing equal the stdio row count; ext has references for 16,464/16,464",
  "evidence": "dataset_audit.json:section3_unittest.core.reference_solution_nonempty, has_reference_true, harness_values; .ext.reference_solution_nonempty"
 },
 {
  "claim": "Unittest parquet user message equals the index statement verbatim in 22,391/22,391 rows and omits entry_point in 7,968/9,521 rows that have one; 84% of core pytest statements contain none of the names the test file imports from solution",
  "evidence": "dataset_audit.json:section3_unittest.prompt_vs_statement, function_name_in_statement_probe, pytest_example (kodcode-a154fafde017)"
 },
 {
  "claim": "R2E is excluded because records lack test_patch (required by the gym executor), all 6,842 F2P ids lack '::' so _clean_ids drops them, PASS_TO_PASS is empty for 120/120, images are not in the manifest, and no R2E row exists in any parquet",
  "evidence": "sources/rl_code_v1/reward/swe_exec_v2.py:33-44,88,112; sources/rl_code_v1/docs/ENVIRONMENT.md:119-124; sources/rl_code_v1/README.md:134-135; dataset_audit.json:section4_r2e.test_patch_in_full_keys, r2e_f2p_ids_with_double_colon, images_in_manifest_json, section5_parquet.index_rows_not_in_parquet"
 },
 {
  "claim": "Parquet rows: core_train 6,516 (unittest 5,781 + repo_patch 735), core_val 162 (146 + 16), extended_train 16,464 (unittest only); columns data_source, prompt(list<struct role,content>), ability, reward_model{ground_truth,style}, extra_info{index,split,task_tag,rubric_profile,rubrics,variant_type,instance_id,exec_backend,harness,p_hat,p_hat_source,difficulty_0_10,difficulty_band,n_f2p,n_p2p,n_tests,context_bucket,lang,image_name,repo}, _source_meta{dataset,variant_type}",
  "evidence": "dataset_audit.json:section5_parquet.per_file.*.rows, data_source, schema; sources/rl_code_v1/build_report.json:12-16"
 },
 {
  "claim": "extra_info.instance_id == reward_model.ground_truth == extra_info.index in 100% of parquet rows; every parquet row joins to an index row with 0 field mismatches; reward looks up extra_info.instance_id with ground_truth fallback",
  "evidence": "dataset_audit.json:section5_parquet.per_file.*.ground_truth==instance_id, join_to_index_by_instance_id, extra_info_vs_learnable_mismatch_counts; sources/rl_code_v1/reward/t15_code_reward.py:108; sources/rl_code_v1/HANDOFF.md:102-104"
 },
 {
  "claim": "Every prompt is [system, user]; the SWE system prompt demands <solution> SEARCH/REPLACE blocks (751/751) while the user-message tail demands one unified diff in a ```diff block (751/751); unittest prompts ask for a single ```python code block; the extractor accepts both SWE formats",
  "evidence": "analysis/example_prompt_swe.txt (system lines 4-20, Task tail); dataset_audit.json:section2_swe.prompt_probe.counts, section5_parquet.output_format_instructions; sources/rl_code_v1/reward/patch_extract.py:12-17; sources/rl_code_v1/docs/REWARD_DESIGN.md:41-57"
 },
 {
  "claim": "SWE prompts are 75,400-562,282 chars (≈21.5k-160.7k tokens at chars/3.5; median 137,979 ≈39.4k); 550 core_train + 10 val rows exceed 30k est. tokens and 491 exceed 32,768, the max_prompt_length in verl_example.sh with filter_overlong_prompts=True; unittest prompts are ≤3,984 chars",
  "evidence": "dataset_audit.json:section5_parquet.per_file.t15_code_rl_core_train.prompt_len_chars_dist_by_source, prompt_gt_30k_tokens_est, prompt_gt_32768_tokens_est, swe_rows_est_tokens_gt_32768_by_variant; sources/rl_code_v1/verl_example.sh:38-40"
 },
 {
  "claim": "F2P test files are shown inside the SWE prompt's repository snapshot in 747/751 rows and gold-patched files in 751/751; snapshot lists 5-98 files (median 22)",
  "evidence": "dataset_audit.json:section2_swe.prompt_probe.counts (f2p_test_file_shown_in_snapshot, gold_files_all_in_snapshot), snapshot_files_included_dist"
 },
 {
  "claim": "Core val (162 rows, 2.43% of core) has 0 instance_id overlap with train but is not repo-disjoint: all 10 SWE repos in val also occur in train; 1 val unittest row (opencodeinstruct-355ff4c96430) is byte-identical in prompt to train row opencodeinstruct-2da3f67cca30",
  "evidence": "dataset_audit.json:section5_parquet.split (train&val=0, swe_repo_overlap_train_val, val_frac_of_core, train&val_identical_prompt_text=1), val_rows_with_user_msg_in_train"
 },
 {
  "claim": "SWE near-duplicates: 7 within-repo problem_statement pairs with SequenceMatcher ratio > 0.9 (all jd__tenacity, one identical), 111 with quick_ratio > 0.9, 1 pair with 5-word shingle Jaccard > 0.9; 91 groups / 262 rows share an identical F2P set; 0 duplicate gold patches",
  "evidence": "dataset_audit.json:section6_near_duplicates.swe"
 },
 {
  "claim": "Unittest exact duplicates: core 7 duplicate-statement groups (14 rows), 5 duplicate-reference groups (11), 52 duplicate-test groups (167); ext 5/11, 20/41, 250/701; 276 ext test-sets identical to a core row; 13 groups of byte-identical prompts across the parquets",
  "evidence": "dataset_audit.json:section6_near_duplicates.unittest, section5_parquet.identical_prompt_groups_detail"
 },
 {
  "claim": "No empty prompts, no empty test lists, no malformed gold patches, no empty statements; images outside the manifest: SWE 0, R2E 120; learnable sif paths are origin-cluster absolute paths",
  "evidence": "dataset_audit.json:section7_suspicious_rows; dataset_audit.json:section2_swe.sif_paths_examples; sources/rl_code_v1/HANDOFF.md:59-62"
 },
 {
  "claim": "Per-instance CSVs and JSON summary were written to the analysis directory; token counts are chars/3.5 estimates with no tokenizer calibration (UNKNOWN)",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/dataset_audit.json:meta; instances_t15_code_{swesmith,unittest,unittest_ext,r2e}.csv (751/5,927/16,464/120 rows)"
 }
]