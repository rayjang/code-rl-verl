{
 "corrections": [
  {
   "claim": "Index row counts: swesmith 751, unittest 5,927, unittest_ext 16,464, r2e 120; instance_id unique within each file and 0 overlap across files; full/learnable have identical id sets and order",
   "verdict": "confirmed",
   "correction": "All counts, uniqueness, 0 cross-file overlap and identical full/learnable id order re-verified independently. One citation slip: build_report.json:2-6 only lists 751/5927/120 (core); the 16,464 figure is at build_report.json:8 (extended_gold.ok) and :11 (extended_kept), and README.md:67.",
   "evidence": "wc -l sources/rl_code_v1/data/index/*.jsonl -> 751/751, 5927/5927, 16464/16464, 120/120; /scratch/r919a03/code_verl_test/data/processed/analysis/_verify2/v_index.json keys *_rows, *_unique, *_same_order, cross_overlap (all 0); sources/rl_code_v1/build_report.json:3-5,8,11"
  },
  {
   "claim": "SWE track has 19 repos = 19 images (1:1), 40 instances per repo except cantools 32 and bottle 39; all 19 images are in images_manifest.json",
   "verdict": "confirmed",
   "correction": "19 distinct repo, 19 distinct image_name, 19 distinct (repo,image) pairs; per-repo counts 40 x17, cantools__cantools.0c6a7871 = 32, bottlepy__bottle.a8dfef30 = 39; 0 images outside the manifest; manifest verified/total = 19/19.",
   "evidence": "_verify2/v_index.json: swe_repos, swe_images, swe_repo_image_1to1, swe_per_repo, swe_images_not_in_manifest=[]; sources/rl_code_v1/data/index/images_manifest.json:137-138; images_t15_code_swesmith.txt (19 lines)"
  },
  {
   "claim": "SWE F2P count min 1 / median 5 / p90 48 / max 2,732; P2P min 0 / median 197 / p90 2,093 / max 5,058; 0 instances with 0 F2P, 1 with 0 P2P (Knio__dominate.9082227e.pr_187); 660/751 have >30 P2P while the judge checks only the first 30",
   "verdict": "confirmed",
   "correction": "Exact match on every number. Judge gate uses PASS_TO_PASS[:30] (t15_code_judge.py:177) and executor runs _clean_ids(p2p)[:30] (swe_exec_v2.py:78); the raw-vs-cleaned difference is moot for SWE because 0 SWE F2P/P2P ids lack '::' and 0 have truncated '[' params.",
   "evidence": "_verify2/v_index.json: swe_f2p_dist {min 1, median 5, p90 48, max 2732}, swe_p2p_dist {0, 197, 2093, 5058}, swe_zero_f2p=[], swe_zero_p2p=[Knio__dominate.9082227e.pr_187], swe_p2p_gt30=660; sources/rl_code_v1/reward/swe_exec_v2.py:78; reward/t15_code_judge.py:177; v_inflect.py output 'F2P ids without :: 0 P2P ids without :: 0, truncated 0'"
  },
  {
   "claim": "All 751 SWE and 120 R2E gold patches start with 'diff --git'; patch_direction is 'fix' for all (apply with reverse=False)",
   "verdict": "confirmed",
   "correction": "751/751 and 120/120 start with 'diff --git'; patch_direction == 'fix' for 751 and 120; judge calls run_one(..., reverse=False) at t15_code_judge.py:192 and run_one_local(..., reverse=False) at :187.",
   "evidence": "_verify2/v_index.json: swe_gold_diffgit=751, r2e_gold_diffgit=120, swe_patch_direction {fix:751}, r2e_patch_direction {fix:120}; sources/rl_code_v1/reward/t15_code_judge.py:12-15,187,192; README.md:126-128; docs/ENVIRONMENT.md:130-139"
  },
  {
   "claim": "47 SWE gold patches (all 40 jaraco__inflect + 7 python-string-similarity) touch a path that the judge's touches_tests() gate rejects (doctest ids in inflect/__init__.py; strsimpy/*_test.py), so their gold would score 0 under the shipped judge",
   "verdict": "confirmed",
   "correction": "Headline confirmed by executing the shipped touches_tests() from t15_code_judge.py on every gold patch with FAIL_TO_PASS + PASS_TO_PASS[:30]: 47 hits = 40 jaraco__inflect (gold edits inflect/__init__.py, which is the file of doctest ids such as inflect/__init__.py::inflect.engine.compare) + 7 luozhouyang__python-string-similarity (gold edits strsimpy/{jaccard,overlap_coefficient x3,cosine,longest_common_subsequence,ngram}_test.py, which are both in the test-id set and match _TESTISH). The parenthetical mechanism in the claim is wrong, though: PASS_TO_PASS is NOT sorted (0/40 inflect instances, 118/751 overall are sorted) and inflect/__init__.py ids do not 'fill the first 30' -- they are only the leading ~7 of P2P[:30] (e.g. 7 inflect + 23 tests/* in the first instance). Only 11/40 inflect instances have inflect/__init__.py ids in F2P (16 ids total); the other 29 are caught solely because inflect/__init__.py appears in P2P[:30] (40/40).",
   "evidence": "_verify2/v_index.json: swe_gold_gate_hits=47, swe_gold_gate_hits_by_repo {jaraco__inflect:40, luozhouyang__python-string-similarity:7}, swe_gold_gate_reason_breakdown {in_test_ids:47}, pss_gate_hits, inflect_gate_hit_f2p_only=11; v_inflect.py output {init_in_f2p:11, init_in_p2p30:40, p2p_sorted:0, p2p30_all_init:0}; sources/rl_code_v1/reward/t15_code_judge.py:51-52,87-98,107-108,176-181; README.md:13; HANDOFF.md:196-199"
  },
  {
   "claim": "No base_commit/branch/test_patch field exists in SWE or R2E records; the buggy state is git branch origin/<instance_id> with test files restored from main, and the commit is the 8-hex suffix embedded in instance_id/image tag/repo (748/751 parse; 3 pr_* ids differ)",
   "verdict": "confirmed",
   "correction": "No key matching commit|branch|sha|test_patch in either SWE file (full keys: instance_id, problem_statement, problem_statement_ko, gold_patch, patch_direction, FAIL_TO_PASS, PASS_TO_PASS, image_name, repo, exec_backend, buggy_files). 748/751 ids parse as <owner>__<repo>.<8hex>.<kind>__<hash> with the hex matching repo and image tag; the 3 exceptions are Knio__dominate.9082227e.pr_{166,184,187} (they still carry the commit 9082227e, only the <kind>__<hash> suffix differs).",
   "evidence": "_verify2/v_index.json: swe_basecommit_like=[], swe_iid_parse_ok=748, swe_iid_parse_bad, t15_code_swesmith_full_keys; sources/rl_code_v1/reward/swe_exec_v2.py:98-105 (git archive origin/<iid>, then git archive main -- <test files>); docs/ENVIRONMENT.md:99-107"
  },
  {
   "claim": "SWE p_hat is a deterministic map of judge_difficulty (trivial 0.75, easy 0.6, medium 0.4, hard 0.25), p_hat_source=judge_label_mapped for 751/751, hence difficulty_band=learnable for all by construction",
   "verdict": "confirmed",
   "correction": "Crosstab (judge_difficulty, p_hat, difficulty_0_10): trivial/0.75/2 x159, easy/0.6/4 x207, medium/0.4/6 x276, hard/0.25/8 x109 -- no other combinations; p_hat_source judge_label_mapped x751; difficulty_band learnable x751; difficulty_model code_rl_judge_v1. All four mapped values lie inside BAND=(0.20,0.80) of measure_phat.py:34, so the band is learnable by construction.",
   "evidence": "_verify2/v_index.json: swe_judge_x_phat, swe_phat_source, swe_band; sources/rl_code_v1/README.md:130-131; harness/measure_phat.py:3-6,34,75-78"
  },
  {
   "claim": "judge_verdict values: drop 430, keep 319, fix 2; semantics undocumented (UNKNOWN); all artifact_leak=blatant (177) and all scope_match in {2,3} (364) are 'drop'; all 430 drop rows are included in core_train (421) and core_val (9)",
   "verdict": "confirmed",
   "correction": "Counts exact. Crosstabs: (blatant,drop)=177 with no blatant/keep; (scope 2,drop)=354 + (scope 3,drop)=10 = 364, keep only occurs with scope 0/1. Parquet SWE rows: core_train {keep 312, drop 421, fix 2}, core_val {drop 9, keep 7}. grep for judge_verdict/artifact_leak/scope_match/test_alignment/issue_quality over README.md, HANDOFF.md, docs/, reward/*.py, harness/*.py, env/, preflight.sh, verl_example.sh returns nothing -> semantics UNKNOWN.",
   "evidence": "_verify2/v_index.json: swe_verdict, swe_verdict_x_leak, swe_verdict_x_scope; _verify2/v_parquet.json: t15_code_rl_core_train_swe_verdict, t15_code_rl_core_val_swe_verdict; grep -rn over sources/rl_code_v1 (empty)"
  },
  {
   "claim": "quality dict fields and distributions: artifact_leak {none 561, blatant 177, mild 13}, issue_quality {0:669,1:81,2:1}, scope_match {2:354,0:271,1:116,3:10}, test_alignment {0:337,1:174,2:172,unknown:68}, ko_translation {null 467,0:275,1:5,2:4}",
   "verdict": "confirmed",
   "correction": "All five distributions match exactly; quality keys are exactly {artifact_leak, issue_quality, ko_translation, scope_match, test_alignment}; ko_translation is null iff problem_statement_ko == problem_statement (751/751; 467 identical, 284 contain Hangul).",
   "evidence": "_verify2/v_index.json: swe_quality_keys, swe_q_artifact_leak, swe_q_issue_quality, swe_q_scope_match, swe_q_test_alignment, swe_q_ko_translation, swe_ko_null_iff_same=751, swe_ko_same=467, swe_ko_hangul=284 (from sources/rl_code_v1/data/index/t15_code_swesmith.learnable.jsonl / .full.jsonl)"
  },
  {
   "claim": "Unittest harness kinds: core function 2,628 / pytest 2,012 / stdio 1,287; ext function 9,902 / pytest 6,562; upstream opencodeinstruct, kodcode, rstar-coder, ko-native; lang en/ko 5,800/127 (core) and 15,644/820 (ext)",
   "verdict": "confirmed",
   "correction": "Exact. upstream x harness: core opencodeinstruct/function 2,501, kodcode/pytest 2,012, rstar-coder/stdio 1,287, ko-native/function 127; ext opencodeinstruct/function 9,082, kodcode/pytest 6,562, ko-native/function 820. Matches README.md:49-52 for ext.",
   "evidence": "_verify2/v_index.json: unittest_harness, unittest_upstream_x_harness, unittest_lang, unittest_ext_harness, unittest_ext_upstream_x_harness, unittest_ext_lang; sources/rl_code_v1/reward/unittest_exec.py:5-12; README.md:49-52"
  },
  {
   "claim": "For pytest-harness rows the tests list always holds exactly 1 item (a whole pytest file) while learnable n_tests counts 'def test_' functions (median 6); for function/stdio n_tests == len(tests)",
   "verdict": "confirmed",
   "correction": "len(tests)==1 for 2,012/2,012 core and 6,562/6,562 ext pytest rows; n_tests equals the count of the harness regex ^\\s*def\\s+test\\w*\\s*\\( in 2,012/2,012 and 6,562/6,562; function/stdio n_tests==len(tests) in 3,915/3,915 core and 9,902/9,902 ext. pytest n_tests median 6 (core range 3-11, ext 3-13). Citation correction: the def-test counting is at unittest_exec.py:119-121 (file written as test_{i}.py at :120, total += count at :121), not :96-104 (that block is the PASSED/FAILED parsing regexes).",
   "evidence": "_verify2/v_index.json: unittest_pytest_len1, unittest_pytest_ntests_eq_deftest, unittest_other_ntests_eq_len, unittest_pytest_ntests_dist, unittest_ext_* equivalents; sources/rl_code_v1/reward/unittest_exec.py:116-121"
  },
  {
   "claim": "Core unittest p_hat is 100% measured (sources measured_pass_at_k n=2,k=8: 4,824; n=2,k=16: 636; n=1,k=4: 419; n=1,k=8: 48; values 0.25/0.5/0.75/0.375/0.625, all in [0.2,0.8]); ext has p_hat=null, difficulty_band=unmeasured for all 16,464",
   "verdict": "confirmed",
   "correction": "Exact: p_hat values core {0.25:2,459, 0.5:2,200, 0.75:1,048, 0.375:182, 0.625:38}; source counts as claimed; band learnable x5,927; difficulty_model kexaone_passk_v1. Ext: p_hat None x16,464, p_hat_source unmeasured x16,464, difficulty_band unmeasured x16,464, difficulty_0_10/difficulty_model None. k=8 rows take only {0.25,0.5,0.75}; 0.375/0.625 only under (n=2,k=16) and (n=1,k=8).",
   "evidence": "_verify2/v_index.json: unittest_phat_source, unittest_phat_vals, unittest_band, unittest_src_x_phat, unittest_ext_phat_source, unittest_ext_phat_vals, unittest_ext_band; sources/rl_code_v1/README.md:132-133"
  },
  {
   "claim": "Core reference_solution is non-empty in 4,640/5,927 (78.3%) rows, equal to has_reference; the 1,287 missing equal the stdio row count; ext has references for 16,464/16,464",
   "verdict": "confirmed",
   "correction": "4,640 non-empty (function 2,628 + pytest 2,012; stdio 0), has_reference true 4,640; ext 16,464/16,464 non-empty and has_reference. Also: `instruction` is the empty string in 100% of core and ext rows.",
   "evidence": "_verify2/v_index.json: unittest_ref_nonempty=4640, unittest_has_reference=4640, unittest_ref_nonempty_by_harness, unittest_ext_ref_nonempty=16464, unittest_instruction_nonempty=0, unittest_ext_instruction_nonempty=0"
  },
  {
   "claim": "Unittest parquet user message equals the index statement verbatim in 22,391/22,391 rows and omits entry_point in 7,968/9,521 rows that have one; 84% of core pytest statements contain none of the names the test file imports from solution",
   "verdict": "confirmed",
   "correction": "user message == statement in 5,781+146+16,464 = 22,391/22,391. Rows with entry_point: 2,089+50+7,382 = 9,521; entry_point absent from the user message by substring test: 7,968 (this number is method-sensitive: 7,962 if the constant system message is included, because entry_points 'rob' (42 rows) and 'solution' (9 rows) are substrings of it; 8,072 with word-boundary matching). Re-running the report's own regex probe reproduces core pytest imported_names_NOT_in_statement = 1,696/2,012 = 84.3% and function called_name_NOT_in_statement = 1,232; ext 5,484/6,562 and 3,533. kodcode-a154fafde017: statement does not contain 'min_penalty', test file starts 'from solution import min_penalty'.",
   "evidence": "_verify2/v_parquet.json: *_ut_user_eq_statement, *_ut_entry_rows; v_followup.py output 'entry rows: 9521 absent(user substring): 7968 absent(sys+user): 7962 absent(user, word-boundary): 8072'; re-run of /scratch/r919a03/code_verl_test/data/processed/analysis/probe_ut_names.py"
  },
  {
   "claim": "R2E is excluded because records lack test_patch (required by the gym executor), all 6,842 F2P ids lack '::' so _clean_ids drops them, PASS_TO_PASS is empty for 120/120, images are not in the manifest, and no R2E row exists in any parquet",
   "verdict": "confirmed",
   "correction": "No test_patch key in full or learnable; 6,842 F2P ids, 0 contain '::' (e.g. HelpersTests.test_basic_auth) so _clean_ids (swe_exec_v2.py:37-39) returns [] -> 'no_valid_f2p' (swe_exec_v2.py:79-80) -> err_kind infra_data (t15_code_judge.py:147-148); PASS_TO_PASS empty 120/120; exec_backend r2e_gym x120; 120 distinct namanjain12/aiohttp_final:<sha> images, 0 in images_manifest.json (all 120 are in images_t15_code_r2e.txt); index_rows_not_in_parquet = {t15_code_r2e:120}. Note the judge still loads R2E indexes via glob (t15_code_judge.py:65-66,70-71), so an R2E id would resolve and then fail as infra_data.",
   "evidence": "_verify2/v_index.json: r2e_test_patch_key=false, r2e_f2p_total=6842, r2e_f2p_with_dcolon=0, r2e_p2p_empty=120, r2e_images_in_manifest=0, r2e_images_in_txt=120; _verify2/v_parquet.json: index_not_in_parquet; sources/rl_code_v1/reward/swe_exec_v2.py:33-44,79-80,88,112; reward/t15_code_judge.py:65-71,147-148; docs/ENVIRONMENT.md:119-124; README.md:134-135"
  },
  {
   "claim": "Parquet rows: core_train 6,516 (unittest 5,781 + repo_patch 735), core_val 162 (146 + 16), extended_train 16,464 (unittest only); columns data_source, prompt(list<struct role,content>), ability, reward_model{ground_truth,style}, extra_info{index,split,task_tag,rubric_profile,rubrics,variant_type,instance_id,exec_backend,harness,p_hat,p_hat_source,difficulty_0_10,difficulty_band,n_f2p,n_p2p,n_tests,context_bucket,lang,image_name,repo}, _source_meta{dataset,variant_type}",
   "verdict": "confirmed",
   "correction": "Row counts and data_source splits exact; schema identical across the three files (pyarrow schema.equals True), extra_info field order exactly as listed; created_by parquet-cpp-arrow 25.0.1; row groups 102/3/258; variant_type counts train swe_32k 344 / swe_64k 258 / swe_128k 133 / ut_function 2,563 / ut_pytest 1,963 / ut_stdio 1,255; val 7/5/4/65/49/32. Matches build_report.json:12-16.",
   "evidence": "_verify2/v_parquet.json: *_rows, *_data_source, *_variant, *_row_groups, *_created_by; schema printed by pq.ParquetFile(...).schema_arrow (extra_info fields list); sources/rl_code_v1/build_report.json:12-16"
  },
  {
   "claim": "extra_info.instance_id == reward_model.ground_truth == extra_info.index in 100% of parquet rows; every parquet row joins to an index row with 0 field mismatches; reward looks up extra_info.instance_id with ground_truth fallback",
   "verdict": "confirmed",
   "correction": "6,516+162+16,464 = 23,142/23,142 rows have instance_id == ground_truth == index; 0 rows fail to join; across the 14 keys present in both parquet extra_info and the learnable index (instance_id, repo, image_name, exec_backend, p_hat, p_hat_source, difficulty_0_10, difficulty_band, n_f2p, n_p2p, context_bucket, harness, lang, n_tests) there are 0 mismatches. Caveat: several parquet values are fillers with no index counterpart and cannot be cross-checked: SWE rows carry harness='pytest' and n_tests=0, unittest rows carry context_bucket=0, image_name='t15_unittest.sif', repo='', n_f2p=n_p2p=0; SWE `lang` is not in the SWE index but equals 'ko' iff problem_statement_ko != problem_statement (751/751).",
   "evidence": "_verify2/v_parquet.json: *_gt_eq_iid_eq_index, *_join_missing=0; v_followup.py output 'keys compared ... mismatches: {}', 'SWE harness values: pytest 751, n_tests 0', 'UT context_bucket 0'; sources/rl_code_v1/reward/t15_code_reward.py:108; HANDOFF.md:102-104"
  },
  {
   "claim": "Every prompt is [system, user]; the SWE system prompt demands <solution> SEARCH/REPLACE blocks (751/751) while the user-message tail demands one unified diff in a ```diff block (751/751); unittest prompts ask for a single ```python code block; the extractor accepts both SWE formats",
   "verdict": "confirmed",
   "correction": "All 23,142 rows have exactly 2 messages with roles (system,user), 0 empty messages. SWE: 735+16 = 751 system messages (one 805-char variant) contain '<solution>' + SEARCH/REPLACE; 751 user messages end with a '# Task' tail requiring one unified diff in a ```diff block (EN x467, KO x284); 0 user tails mention SEARCH. Unittest: one system variant 'You are an expert programmer. Solve the problem and reply with a single ```python code block containing the complete solution.' x22,391. patch_extract.py cascade: 1 fenced_diff ... 6 search_replace (needs buggy_files, :83-84).",
   "evidence": "_verify2/v_parquet.json: *_nmsgs, *_roles, *_empty_msgs, *_swe_sys_search_replace, *_swe_user_diff_block, *_swe_user_tail_search_replace=0, *_ut_sys_variants, *_swe_tail_en, *_swe_tail_ko; analysis/example_prompt_swe.txt lines 4-20 and tail; sources/rl_code_v1/reward/patch_extract.py:12-17,115-150; docs/REWARD_DESIGN.md:41-57"
  },
  {
   "claim": "SWE prompts are 75,400-562,282 chars (≈21.5k-160.7k tokens at chars/3.5; median 137,979 ≈39.4k); 550 core_train + 10 val rows exceed 30k est. tokens and 491 exceed 32,768, the max_prompt_length in verl_example.sh with filter_overlong_prompts=True; unittest prompts are ≤3,984 chars",
   "verdict": "confirmed",
   "correction": "Min 75,400 / max 562,282 hold over all 751 SWE rows; >30k est. tokens = 550 train + 10 val = 560; >32,768 = 482 train + 9 val = 491 (all 258+5 swe_64k, all 133+4 swe_128k, and 91 of 351 swe_32k, all 91 in train). Scope caveat on the median: 137,979 (and p90 440,321) are the core_train-only (735-row) figures; over all 751 SWE rows the median is 138,791 chars (≈39.7k tok) and p90 ≈439,400. Unittest max 3,984 chars (core) / 2,511 (ext). verl_example.sh:38 max_prompt_length=32768, :40 filter_overlong_prompts=True; chars/3.5 is an uncalibrated estimate.",
   "evidence": "_verify2/v_parquet.json: t15_code_rl_core_train_len_t15_repo_patch {min 75400, median 137979, max 562282}, *_gt30k_tok (550/10/0), *_gt32768_tok (482/9/0), *_gt32768_by_variant; v_followup.py output 'SWE 751 len: min 75400 median 138791 p90 439400 max 562282'; sources/rl_code_v1/verl_example.sh:38-40"
  },
  {
   "claim": "F2P test files are shown inside the SWE prompt's repository snapshot in 747/751 rows and gold-patched files in 751/751; snapshot lists 5-98 files (median 22)",
   "verdict": "confirmed",
   "correction": "F2P file shown: 731 train + 16 val = 747; the 4 exceptions are cantools__cantools.0c6a7871.combine_file__{1n52hkra,2uo4gs8y} and pygments__pygments.27649ebb.combine_file__{4m8o66cm,10iyw9d8}. Gold-touched files all in snapshot 735+16 = 751; some test-ish file present in 734+16 = 750. 'Files included (N)' over 751 rows: min 5, median 22, max 98.",
   "evidence": "_verify2/v_parquet.json: *_swe_f2p_shown, *_swe_f2p_not_shown, *_swe_gold_in_snapshot, *_swe_any_test_in_snapshot, *_swe_snapshot_nfiles; v_followup.py output 'snapshot files 751: min 5 median 22 max 98'"
  },
  {
   "claim": "Core val (162 rows, 2.43% of core) has 0 instance_id overlap with train but is not repo-disjoint: all 10 SWE repos in val also occur in train; 1 val unittest row (opencodeinstruct-355ff4c96430) is byte-identical in prompt to train row opencodeinstruct-2da3f67cca30",
   "verdict": "confirmed",
   "correction": "162/(6,516+162) = 2.43%; train&val = train&ext = val&ext = 0; val has 10 distinct SWE repos, all 10 present in train (19 repos); val row opencodeinstruct-355ff4c96430 has the same full prompt as train row opencodeinstruct-2da3f67cca30 and ext rows opencodeinstruct-22aff0155a0d and opencodeinstruct-1eaa8a612c11 (that 4-row group spans 3 distinct test sets).",
   "evidence": "_verify2/v_parquet.json: overlap_train_val=0, overlap_train_ext=0, overlap_val_ext=0, val_frac_core=0.0243, val_swe_repos=10, val_swe_repos_in_train=10, val_user_in_train, identical_prompt_groups_detail"
  },
  {
   "claim": "SWE near-duplicates: 7 within-repo problem_statement pairs with SequenceMatcher ratio > 0.9 (all jd__tenacity, one identical), 111 with quick_ratio > 0.9, 1 pair with 5-word shingle Jaccard > 0.9; 91 groups / 262 rows share an identical F2P set; 0 duplicate gold patches",
   "verdict": "confirmed",
   "correction": "Independent recomputation: 14,497 within-repo pairs; quick_ratio>0.9 = 111; ratio>0.9 = 7, all in swesmith/jd__tenacity.0d40e76f, including combine_module__jua0momz vs combine_module__xor0ajnm at ratio 1.0; 5-word shingle Jaccard >0.9 = 1 pair, >0.5 = 15; identical FAIL_TO_PASS sets: 91 groups / 262 rows; duplicate gold_patch groups 0; exact duplicate problem_statement groups 1.",
   "evidence": "_verify2/v_dupes.py output; _verify2/v_index.json: swe_f2p_identical_groups=[91,262], swe_gold_dup=0, swe_ps_dup_groups=1"
  },
  {
   "claim": "Unittest exact duplicates: core 7 duplicate-statement groups (14 rows), 5 duplicate-reference groups (11), 52 duplicate-test groups (167); ext 5/11, 20/41, 250/701; 276 ext test-sets identical to a core row; 13 groups of byte-identical prompts across the parquets",
   "verdict": "confirmed",
   "correction": "All counts reproduced with whitespace-normalised statement/reference and JSON-serialised tests. 13 identical-prompt groups confirmed; note the report body's breakdown ('4 within core_train, 5 spanning core_train<->ext, 4 within ext, 1 spanning train/val/ext') sums to 14 -- the actual split is 4 / 4 / 4 / 1. The pair opencodeinstruct-ca832f659892 / opencodeinstruct-34dd8517835b is the only identical-prompt group that also shares an identical test set.",
   "evidence": "_verify2/v_index.json: unittest_dup_statement=[7,14], unittest_dup_reference=[5,11], unittest_dup_tests=[52,167], unittest_ext_dup_statement=[5,11], unittest_ext_dup_reference=[20,41], unittest_ext_dup_tests=[250,701], ext_tests_in_core=276; _verify2/v_parquet.json: identical_prompt_groups=13, identical_prompt_span_types, identical_prompt_groups_distinct_tests"
  },
  {
   "claim": "No empty prompts, no empty test lists, no malformed gold patches, no empty statements; images outside the manifest: SWE 0, R2E 120; learnable sif paths are origin-cluster absolute paths",
   "verdict": "confirmed",
   "correction": "0 empty prompts / 0 empty messages in all three parquets; 0 empty tests (core, ext); 0 empty statements; 0 SWE/R2E gold patches not starting with 'diff --git'; images outside manifest SWE 0/751, R2E 120/120; sif paths like /scratch/rl/docker-env/swe_smith/<image>.sif (basename == image basename + .sif in 751/751) and /scratch/rl/docker-env/r2e_gym/aiohttp_final_<sha>.sif, matching the origin-cluster default D in swe_exec_v2.py:24.",
   "evidence": "_verify2/v_parquet.json: *_empty_prompt=0, *_empty_msgs=0; _verify2/v_index.json: unittest_empty_tests=0, unittest_ext_empty_tests=0, *_empty_statement=0, swe_gold_diffgit=751, r2e_gold_diffgit=120, swe_images_not_in_manifest=[], r2e_images_in_manifest=0, swe_sif_sample, r2e_sif_sample, swe_sif_basename_match=751; sources/rl_code_v1/reward/swe_exec_v2.py:24; HANDOFF.md:59-62"
  },
  {
   "claim": "Per-instance CSVs and JSON summary were written to the analysis directory; token counts are chars/3.5 estimates with no tokenizer calibration (UNKNOWN)",
   "verdict": "confirmed",
   "correction": "Files exist: instances_t15_code_swesmith.csv (752 lines = 751 + header), instances_t15_code_unittest.csv (5,928), instances_t15_code_unittest_ext.csv (16,465), instances_t15_code_r2e.csv (121), header exactly 'instance_id,repo_or_image,data_source,n_f2p,n_p2p,p_hat,difficulty_band,subset,has_gold_patch,has_buggy_files,prompt_len_chars,harness_kind,language'; dataset_audit.json meta.token_estimate = 'approx_tokens = chars/3.5 (no tokenizer run ...)'. R2E rows have blank prompt_len_chars and language, as the report states.",
   "evidence": "wc -l and head of /scratch/r919a03/code_verl_test/data/processed/analysis/instances_t15_code_*.csv; /scratch/r919a03/code_verl_test/data/processed/analysis/dataset_audit.json meta"
  }
 ],
 "additional_findings": "## Additional findings (things the report missed or got slightly wrong)\n\n**1. The executor's test-file restore step undoes the injected bug for the same 47 instances (major, missed).**\n`swe_exec_v2.run_one` builds `test_files = {t.split(\"::\")[0] for t in (f2p + p2p)}` from FAIL_TO_PASS + PASS_TO_PASS[:30] (sources/rl_code_v1/reward/swe_exec_v2.py:99) and then runs `git archive main -- <test_files> | tar -x -C /wd/tb` (swe_exec_v2.py:105), i.e. it overwrites those paths in the buggy checkout with the clean `main` version (ENVIRONMENT.md:104-105 defines `main` as the clean state). For the 40 jaraco__inflect instances `inflect/__init__.py` is in that set (it is a P2P doctest-id file in 40/40) and for the 7 python-string-similarity instances the `strsimpy/*_test.py` file is; in all 47 cases the set of gold-touched files is entirely contained in the restore set (47/47, `_verify2/v_followup.py`), so the buggy source is replaced by the fixed source *before* the model patch is applied (runner, swe_exec_v2.py:118-119). Consequences (inferred from code, not executed): (a) even if the `touches_tests` gate were relaxed, gold would likely fail to apply (`patch_apply_fail`, 0.05) because the file is already clean; (b) any patch that applies to some other non-test file would see all F2P pass and score 1.00 -- a reward-hack / label-noise channel on 47/751 (6.3%) SWE instances. The report only noted the gate (reward ceiling 0), not that the environment itself is broken for these rows.\n\n**2. Doctest ids need doctest collection (UNKNOWN whether enabled).** 11 inflect instances have F2P ids of the form `inflect/__init__.py::inflect.engine.compare` and 40 have them in P2P[:30] (`_verify2/v_inflect.py`). The runner passes only `python -m pytest -rA --tb=no --color=no -p no:cacheprovider <ids>` (swe_exec_v2.py:122) with no `--doctest-modules`; `_pytest_parse` requires `len(matches) > 0` (swe_exec_v2.py:69), so uncollected ids count as failed. Whether the image's pytest config adds `--doctest-modules` is UNKNOWN (no pytest.ini/pyproject.toml/setup.cfg is shown in the inflect snapshots; env/ has no per-repo config).\n\n**3. README.md:13 (\"every instance's gold passes its own tests\") demonstrably covers only the unittest track.** HANDOFF.md:194 records the gold sweep as \"core 229건(3.7%), ext 1,045건(6.0%) 제거\" and ENVIRONMENT.md:219 says the sweep ran on 6,158 instances (6,158 - 229 = 5,929 ≈ 5,927 core unittest). HANDOFF.md:192 says the SWE exec path was checked only on a synthetic fixture and HANDOFF.md:196-199 / REWARD_DESIGN.md:264-265 state SWE gold→resolved was never run. So the SWE gold patches (751) were never executed; the 47-instance problem is consistent with that.\n\n**4. Wrong constants in the report body (not in the key-fact list):**\n- \"88 instances >105k chars\" for buggy_files: 88 is the count for the raw JSON-encoded `buggy_files` string length; decoded file content >105,000 chars is 41 (≥100,000: 85) (`_verify2/v_followup.py`).\n- R2E \"F2P median 40\": the two middle values are 39 and 40, so the median is 39.5.\n- Identical-prompt breakdown sums to 14 (4+5+4+1) but there are 13 groups; actual 4 within core_train, 4 core_train↔ext, 4 within ext, 1 train/val/ext.\n- Key fact 1 cites build_report.json:2-6 for all four counts, but 16,464 appears only at build_report.json:8/11.\n- Key fact 11 cites unittest_exec.py:96-104 for the def-test counting; the counting is at unittest_exec.py:119-121.\n\n**5. Key fact 5's mechanism sentence is wrong even though the count is right.** PASS_TO_PASS is not sorted (0/40 inflect, 118/751 overall), and `inflect/__init__.py` ids are only the leading ~7 of P2P[:30]; the gate fires because that one file is in the P2P[:30] file set for 40/40 (F2P alone would catch only 11/40).\n\n**6. Parquet filler values not present in the index (unchecked by the join).** SWE rows carry `harness=\"pytest\"`, `n_tests=0`; unittest rows carry `context_bucket=0`, `image_name=\"t15_unittest.sif\"`, `repo=\"\"`, `n_f2p=n_p2p=0`; SWE `lang` is derived (ko iff problem_statement_ko != problem_statement, 751/751). The \"0 mismatches\" claim holds only for the 14 keys that exist on both sides.\n\n**7. entry_point-absence count is method-sensitive.** 7,968 (substring, user message), 7,962 (substring, system+user: entry_points `rob` x42 and `solution` x9 are substrings of the constant system prompt), 8,072 (word-boundary). The direction of the finding is robust; the exact constant is not.\n\n**8. Sanity notes that strengthen the report:** SWE F2P/P2P contain 0 ids without `::` and 0 truncated `[` params and F2P∩P2P is empty for all 751, so the judge's raw-id gate (t15_code_judge.py:177) and the executor's cleaned-id list (swe_exec_v2.py:77-78) select the same first-30 P2P ids. `t15_code_judge._load()` also globs the R2E indexes (t15_code_judge.py:65-66,70-71), so R2E ids resolve in the judge and fail as `no_valid_f2p` → `infra_data` rather than `unknown_instance`.\n\nScratch outputs for this verification: /scratch/r919a03/code_verl_test/data/processed/analysis/_verify2/{v_index.py,v_index.json,v_parquet.py,v_parquet.json,v_inflect.py,v_dupes.py,v_followup.py}."
}