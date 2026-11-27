{
 "corrections": [
  {
   "claim": "Harness env knobs: RL_INDEX_DIR (default ../data/index), MODE (default 'contract'), TRACK (default 'unittest'), N (default 20)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:29 `INDEX_DIR = os.environ.get(\"RL_INDEX_DIR\", abspath(_HERE/../data/index))`, :30 setdefault export, :31 `MODE = ...\"contract\"`, :32 `TRACK = ...\"unittest\"`, :33 `N = int(...\"20\")`"
  },
  {
   "claim": "Ladder invariants: range [0,1], F2P monotone over i/50, P2P monotone over i/30, resolved is max, apply_fail > no_patch, p2p_broken < f2p_half, invalid == 0, one regression > 0.8",
   "verdict": "confirmed",
   "correction": "Values recomputed from the shipped constants (t15_code_judge.py:30-44): no_patch 0.0, apply_fail 0.05, invalid 0.0, f2p0 0.10, f2p_half 0.3121, f2p_all 1.0, f2p_all_p2p_broken 0.2125, score_of('ran',1,29/30)=0.8461; both monotonicity loops evaluate True.",
   "evidence": "t15_code_harness.py:59 range, :60-61 F2P loop `range(1,51)` step i/50, :62-63 P2P loop `range(1,31)` step i/30, :64 max, :65-66 apply_fail>no_patch, :67-68 broken<half, :69 invalid==0.0, :70-71 `score_of(\"ran\",1.0,29/30) > 0.8`; python3 -B evaluation of reward/t15_code_judge.py:101-116"
  },
  {
   "claim": "Contract check uses dummy responses ('```python\\ndef f(): return 1\\n```' and '설명만 하고 끝'), not gold; checks identical key set, required 3 keys, scalar types, answer_match in {0,1}, score in [-1,1], relaxed determinism (>= half of first 5 identical)",
   "verdict": "confirmed",
   "correction": "Precision: the determinism threshold is `same >= max(1, len(a)//2)` with len(a)=min(5,len(rows)), i.e. floor(n/2) — 2 of 5 (40%), not 'half'. Also rows are built unittest-first (:80-84) then SWE (:85-88), so with N>=5 the determinism sample is unittest rows only.",
   "evidence": "t15_code_harness.py:84 `\"```python\\ndef f(): return 1\\n```\"`, :88 `\"설명만 하고 끝\"`, :94-95 keysets, :96 3 keys, :97-100 types, :101 answer_match, :102 score range, :104-109 determinism `same >= max(1, len(a) // 2)`"
  },
  {
   "claim": "Exec unittest pass = sep >= 0.9*n and infra <= 10%; gold = run_tests(reference_solution), empty = run_tests('def _nothing(): pass')",
   "verdict": "confirmed",
   "correction": "n = len(insts) - infra (:154); the infra bound is `infra <= 0.1 * max(1, len(insts))` (:156). Only gold err in {timeout, exec_error} counts as infra (:147); a gold `canary_cheat`/`no_code` counts as separation failure.",
   "evidence": "t15_code_harness.py:145 `g = UT.run_tests(d[\"reference_solution\"], d)`, :146 `e = UT.run_tests(\"def _nothing(): pass\", d)`, :147-149, :150 `g[1] and g[0] == g[1] and e[0] < g[0]`, :154-156"
  },
  {
   "claim": "Exec SWE pass requires 100% of first N instances: judge(iid, gold_patch).resolved and not judge(iid,'').resolved",
   "verdict": "confirmed",
   "correction": "Confirmed as stated; but see additional findings: this 100% gate is unattainable for N>=4 on the shipped index because the 4th full record's gold patch is rejected by touches_tests.",
   "evidence": "t15_code_harness.py:159 `insts = load(\"t15_code_swesmith\")[:N]`, :162 `judge(d[\"instance_id\"], d[\"gold_patch\"])`, :163 `judge(d[\"instance_id\"], \"\")`, :167 `sep += gold_ok and not e.get(\"resolved\")`, :168 `insts and sep == len(insts)`"
  },
  {
   "claim": "Harness exit code: 1 if any check failed else 0; prints '통과 - 본학습 연결 가능' on success",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "t15_code_harness.py:176 `'통과 - 본학습 연결 가능' if not _fail else '실패 ' + str(_fail)`, :178 `return 1 if _fail else 0`, :182 `sys.exit(main())`"
  },
  {
   "claim": "judge(iid, '') short-circuits with err='empty_patch' before any container launch, so the SWE 'empty -> not resolved' half of the harness never executes tests",
   "verdict": "confirmed",
   "correction": "Order inside judge: _load() (:157) and unknown_instance check (:158-160) run first; then extract_patch('') returns ('', 'none') (patch_extract.py:117-119) and :173-174 returns _blank('empty_patch') with resolved=False, before touches_tests (:178) and before run_one/run_one_local (:186-192).",
   "evidence": "reward/t15_code_judge.py:171-174 `patch, fmt = extract_patch(text, buggy_files)`; `if not patch.strip(): return _blank(\"empty_patch\", fmt)`; reward/patch_extract.py:117-119; _blank at :119-123 sets resolved False"
  },
  {
   "claim": "measure_phat: K default 8, BAND=(0.20,0.80), ROLLOUT_CMD formatted with {instance_id} and {k}, run via shell with 3600s timeout, stdout parsed as JSON list",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "harness/measure_phat.py:30 `K = int(os.environ.get(\"K\", \"8\"))`, :34 `BAND = (0.20, 0.80)`, :40 `CMD.format(instance_id=iid, k=K)`, :41 `subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=3600)`, :43-44 `json.loads(p.stdout)` list else `[str(v)]`"
  },
  {
   "claim": "measure_phat updates p_hat=round(p,4), p_hat_source='measured_rollout(n=..,k=..)', difficulty_0_10=int(round(10*(1-p))), difficulty_band learnable iff 0.2<=p<=0.8, and rewrites <TAG>.learnable.jsonl in place",
   "verdict": "confirmed",
   "correction": "Band test is inclusive `BAND[0] <= p <= BAND[1]`; p = n_ok/len(resp) uses the number of responses actually returned, not K (:74).",
   "evidence": "harness/measure_phat.py:51 path `IDX/<TAG>.learnable.jsonl`, :75 `round(p, 4)`, :76 `f\"measured_rollout(n={len(resp)},k={K})\"`, :77 `int(round(10 * (1 - p)))`, :78 band, :83-85 rewrite same path"
  },
  {
   "claim": "Fixture convention: main = clean + tests; <instance_id> branch = buggy + tests removed via git rm; gold_patch generated by git diff <IID> main -- demo/core.py",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "harness/make_swe_fixture.py:110-115 main clean+tests commit 'clean', :118 `git checkout -q -b IID`, :119 BUGGY, :120 `git rm -q -r tests`, :122 commit, :123 back to main; :86 `git diff IID main -- demo/core.py` (+ trailing newline :87)"
  },
  {
   "claim": "Fixture records: exec_backend 'local', image_name/sif 'local://fixture', patch_direction 'fix', 2 F2P + 2 P2P in the same test file, pyproject addopts --color=yes as ANSI trap",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "harness/make_swe_fixture.py:60-63 `addopts = \"--color=yes\"`, :128-129 image_name/exec_backend, :136 patch_direction, :137-140 F2P/P2P all `tests/test_core.py::...`, :142-143 learnable sif `local://fixture`"
  },
  {
   "claim": "ut_python_sif.sh exec line: apptainer exec --no-home --cleanenv --net --network=none --bind $PWD --pwd $PWD $T15_UNITTEST_SIF python3 \"$@\"; T15_UNITTEST_SIF mandatory",
   "verdict": "confirmed",
   "correction": "The binary is `$BIN` = first of apptainer/singularity on PATH (:21), exit 127 if neither (:22) — not literally 'apptainer'.",
   "evidence": "env/ut_python_sif.sh:19 `: \"${T15_UNITTEST_SIF:?...}\"`, :21-22 BIN, :24-27 `exec \"$BIN\" exec --no-home --cleanenv --net --network=none --bind \"$PWD\" --pwd \"$PWD\" \"$T15_UNITTEST_SIF\" python3 \"$@\"`"
  },
  {
   "claim": "unittest_exec passes a scrubbed env to subprocesses that does not include T15_UNITTEST_SIF, so the wrapper's mandatory-variable guard would fail",
   "verdict": "confirmed",
   "correction": "Consequence not stated in the report: with the wrapper chmod +x, the guard exits 1 with a plain stderr message (no `__EXEC_ERROR__` marker), so for function/stdio harnesses every assertion is counted as a model failure, not infra (unittest_exec.py:174-183, _infra_guard :286-288) — the harness prints '분리 실패' rather than an infra count. Without +x, PermissionError -> `__EXEC_ERROR__` -> exec_error (infra).",
   "evidence": "reward/unittest_exec.py:66-78 `_child_env` keys (PATH, HOME, TMPDIR, PYTHONDONTWRITEBYTECODE, PYTHONHASHSEED, OPENBLAS/OMP/MKL_NUM_THREADS, PYTEST_DISABLE_PLUGIN_AUTOLOAD, + SYSTEMROOT/COMSPEC/TEMP/TMP/LANG/LC_ALL if set), :86-88 `env=_child_env(cwd)`; grep shows T15_UNITTEST_SIF only in preflight.sh:75,79, HANDOFF.md:43, verl_example.sh:12, env/ut_python_sif.sh:4,19,27"
  },
  {
   "claim": "SWE pass 1: [SING, exec, --bind wd:/wd, sif, bash, -c, 'cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test files> | tar -x -C /wd/tb'] timeout 300",
   "verdict": "confirmed",
   "correction": "iid is shlex-quoted; test files = sorted unique path parts of f2p + p2p[:30] ids (:99-100).",
   "evidence": "reward/swe_exec_v2.py:102-106 exact argv and `timeout=300`; :107-110 branch_extract_fail / extract_timeout; :111 `binds += [\"--bind\", f\"{wd}/tb:/testbed\"]`"
  },
  {
   "claim": "SWE pass 2: [SING, exec, --writable-tmpfs] + binds + [sif, bash, /wd/runner.sh]; runner applies git apply -v --unsafe-paths || patch -p1 --fuzz=5 || echo PATCH_APPLY_FAIL, then pytest -rA --tb=no --color=no -p no:cacheprovider; no network/env isolation flags",
   "verdict": "confirmed",
   "correction": "Apply chain runs only `if [ -s /wd/model.patch ]` (:118); `-R` is inserted when reverse=True (:119); for kind=gym a test.patch apply is inserted before pytest (:112-113,121).",
   "evidence": "reward/swe_exec_v2.py:114-123 runner text, :127 `[SING, \"exec\", \"--writable-tmpfs\"] + binds + [sif, \"bash\", \"/wd/runner.sh\"]`; the only flags anywhere in the file are --bind (:90-92,103,111) and --writable-tmpfs (:127)"
  },
  {
   "claim": "P2P is truncated to the first 30 ids in both container and local backends",
   "verdict": "confirmed",
   "correction": "Evidence for the local backend is reward/swe_exec_local.py:58 (report cited only swe_exec_v2.py:78). Truncation is applied after `_clean_ids` (dedup / fragment drop), so it is the first 30 cleaned ids. t15_code_judge.py:177 also uses `[:30]` for touches_tests.",
   "evidence": "reward/swe_exec_v2.py:78 `p2p = _clean_ids(p2p)[:30]`; reward/swe_exec_local.py:58 `p2p = _clean_ids(p2p)[:30]`; reward/t15_code_judge.py:177"
  },
  {
   "claim": "unittest.def: python:3.11-slim-bookworm, pip installs pytest==8.3.4/numpy==2.2.1/sympy==1.13.3, env sets PYTHONHASHSEED=0 and PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, %test asserts py3.11 + pytest + numpy/sympy",
   "verdict": "confirmed",
   "correction": "The version pins are not in unittest.def; they are in env/requirements.unittest.txt:4-6, copied by %files (unittest.def:18-19) and installed by `pip install -r /opt/requirements.txt` (:29).",
   "evidence": "env/unittest.def:1-2, :18-19, :29, :37 `PYTHONHASHSEED=0`, :44 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, :50-53 %test; env/requirements.unittest.txt:4-6"
  },
  {
   "claim": "bootstrap_swe.sh flow: runtime check -> verify_images (wrong path $ROOT/../build/verify_images.py, silently skipped) -> pull -> retarget CHECK=1 -> MODE=exec TRACK=swe N=$N_VERIFY harness; exits with harness rc",
   "verdict": "confirmed",
   "correction": "'Silently' is inaccurate: only verify_images' stderr is discarded (`2>/dev/null`, :60); on failure line 61 prints '(verify_images.py 미포함 — 목록 N종을 그대로 진행)' to stdout. Path is wrong: ROOT is rl_code_v1, `$ROOT/../build/` does not exist (ls), the script ships at env/verify_images.py. Pull is skipped when SKIP_PULL=1 (:64-70). N_VERIFY default 5 (:23).",
   "evidence": "env/bootstrap_swe.sh:29-49 runtime, :57-62 verify step, :64-70 pull, :73 `RL_SIF_ROOT=\"$DEST\" CHECK=1 $PY retarget_sif_paths.py || die`, :76-80 exports + `MODE=exec TRACK=swe N=\"$N_VERIFY\"`, :102 `exit $rc`; `ls ../build` -> No such file"
  },
  {
   "claim": "retarget_sif_paths.py rewrites only the 'sif' field of t15_code_swesmith/t15_code_r2e learnable.jsonl to <RL_SIF_ROOT>/<exec_backend>/<basename(image_name) with ':'->'_'>.sif; CHECK=1 only counts missing files and never changes exit status",
   "verdict": "confirmed",
   "correction": "exec_backend defaults to 'swe_smith' when absent (:28); backslashes normalised to '/' (:30); RL_SIF_ROOT is mandatory (sys.exit at :18-19). No sys.exit after CHECK, so exit 0 regardless and the file is rewritten regardless (:33-35).",
   "evidence": "env/retarget_sif_paths.py:21 tags, :22 `.learnable.jsonl`, :28-30 `base = r[\"image_name\"].rsplit(\"/\", 1)[-1].replace(\":\", \"_\") + \".sif\"; r[\"sif\"] = os.path.join(ROOT, backend, base)`, :31-32 count, :37-38 print only"
  },
  {
   "claim": "pull script sif naming: sif=\"$DEST/${img##*/}.sif\"; sif=\"${sif//:/_}\" (basename after last '/', ':' -> '_', plus .sif)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "env/pull_swesmith_images.sh:33 `sif=\"$DEST/${img##*/}.sif\"`, :34 `sif=\"${sif//:/_}\"`"
  },
  {
   "claim": "verify_images.py queries auth.docker.io for a pull token then registry-1.docker.io/v2/<repo>/manifests/<tag>, resolves amd64 in multi-arch indexes, writes {images:[{image,status,layers,compressed_bytes,digest}],verified,total,compressed_total_bytes}, exit 1 on any failure",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "env/verify_images.py:34-36 token URL, :38 manifests URL, :43-51 amd64 selection (`no_amd64` :47), :81-85 JSON shape, :87 `return 1 if bad else 0`; shipped data/index/images_manifest.json matches shape"
  },
  {
   "claim": "Authors state apptainer exec was never actually invoked and ut_python_sif.sh never executed (no apptainer in the dev environment)",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "HANDOFF.md:196 '**검증 못 함** (이 환경에 apptainer 가 없음)', :198-199 '`apptainer exec` 실제 호출 — ... singularity 인자 조립만 미검증', :200-201 '`env/ut_python_sif.sh` 래퍼 — ... 실행 확인을 못 했습니다'"
  },
  {
   "claim": "Authors state SWE-track gold->resolved was never actually run because .sif/singularity were absent",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "docs/REWARD_DESIGN.md:262 '**검증 못 함 — 실행 환경이 여기 없음**', :264-265 '`.sif` 컨테이너와 singularity 가 이 자리에 없어 **SWE 트랙의 gold→resolved 는 실제로 돌려보지 못했습니다.**'"
  },
  {
   "claim": "ut_python_sif.sh header states it was written on Windows and not verified with apptainer",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "env/ut_python_sif.sh:15-16 '⚠ 이 스크립트는 Windows 개발 환경에서 작성돼 apptainer 로 실제 실행 검증을 하지 못했습니다.'"
  },
  {
   "claim": "_run2 work dirs are never cleaned by the harness; async_wrap.cleanup_run_dir removes dirs older than SWE_RUN_TTL_SEC (default 7200) under SWE_RUN_DIR",
   "verdict": "confirmed",
   "correction": "Root default chain: SWE_RUN_DIR, else $SWE_DOCKER_ENV/_run2, else /scratch/rl/docker-env/_run2 (:86-88); only immediate subdirectories are considered (:93-96).",
   "evidence": "grep rmtree|cleanup|remove( over reward/swe_exec_v2.py, reward/t15_code_judge.py, harness/t15_code_harness.py, reward/t15_code_reward.py -> no matches; reward/async_wrap.py:35 `RUN_DIR_TTL = float(os.environ.get(\"SWE_RUN_TTL_SEC\", \"7200\"))`, :81-101 cleanup_run_dir"
  },
  {
   "claim": "sample.jsonl has 6 records: 3 t15_repo_patch (swe_32k/64k/128k) and 3 t15_unittest_impl (ut_function); reward lookup key is extra_info.instance_id or reward_model.ground_truth; rows carry no tests/gold",
   "verdict": "confirmed",
   "correction": "Verified by parsing: 6 lines; lines 1-3 data_source t15_repo_patch with _source_meta.variant_type swe_32k/swe_64k/swe_128k; lines 4-6 t15_unittest_impl / ut_function; reward_model.ground_truth == extra_info.instance_id in all 6; extra_info has only counts (n_f2p, n_p2p, n_tests), no tests/gold_patch/FAIL_TO_PASS.",
   "evidence": "sample.jsonl (wc -l = 6; python parse); reward/t15_code_reward.py:108 `iid = str(ei.get(\"instance_id\") or ground_truth or \"\")`"
  },
  {
   "claim": "All scripts in the checkout are mode -rw-r--r-- (no exec bit); preflight anticipates this and unittest_exec exec's UT_PYTHON directly",
   "verdict": "confirmed",
   "correction": "",
   "evidence": "ls -la of rl_code_v1, env/, harness/, reward/: every file -rw-r--r-- (e.g. env/ut_python_sif.sh, preflight.sh, harness/t15_code_harness.py); preflight.sh:45-49 `if [ -x env/ut_python_sif.sh ] ... warn ... chmod +x ...`; reward/unittest_exec.py:25 `PY = os.environ.get(\"UT_PYTHON\", sys.executable)`, :86 `subprocess.run(args, ...)` with args[0]=PY"
  }
 ],
 "additional_findings": "## Important things the report missed (all read-only, `python3 -B` so no bytecode was written under sources)\n\n### 1. The SWE exec gate is unattainable on the shipped index for N >= 4 — gold patches are rejected by the judge's own cheat filter\n`judge()` runs `touches_tests(patch, f2p_ids + p2p_ids[:30])` on **every** patch, gold included (`reward/t15_code_judge.py:176-181`), and `touches_tests` blocks any path that is in the set of files named by F2P/P2P ids **or** matches `_TESTISH` (`:51-52,94-97`). Evaluating this over `data/index/t15_code_swesmith.full.jsonl`:\n- **47 of 751 gold patches (6.3%) are blocked** (`state=\"invalid\"`, `err=\"patch_touches_tests\"`, `resolved=False`, score 0.0).\n  - 40 are `jaraco__inflect.*`: the P2P ids are doctests inside the source file (`inflect/__init__.py::inflect.bysize`, ...), so `inflect/__init__.py` is in the \"test file\" set, and the gold patch's only file is `inflect/__init__.py` (verified for index 55, `jaraco__inflect.c079a96a.func_basic__cey00xv0`).\n  - 7 are `luozhouyang__python-string-similarity.*`: the injected bug lives in a `strsimpy/*_test.py` module (gold header `diff --git a/strsimpy/jaccard_test.py ...`), which trips both `_test.py$` and the F2P-file set.\n- The **4th record in file order** (0-based index 3, `luozhouyang__python-string-similarity.115acaac.func_pm_ctrl_shuffle__ni1hji13`) is one of them. `check_exec` takes `load(\"t15_code_swesmith\")[:N]` in file order and requires `sep == len(insts)` (`harness/t15_code_harness.py:159,168`). Therefore `MODE=exec TRACK=swe` **fails for every N >= 4** regardless of container correctness — including `bootstrap_swe.sh`'s default `N_VERIFY=5` (`env/bootstrap_swe.sh:23,79`) and the documented `N=10` (`docs/REWARD_DESIGN.md:268`, `docs/ENVIRONMENT.md:144`). Only `N<=3` (e.g. preflight's suggested `N=2`, `preflight.sh:118`) can pass. The bootstrap triage text (`bootstrap_swe.sh:92-99`) does not list `err='patch_touches_tests'` as a cause.\n- Training consequence: these 47 instances are unsolvable — the correct fix scores 0 (`score_of(\"invalid\",...)=0.0`, `t15_code_judge.py:107-108`).\n- Second-order hole for the 40 inflect instances: pass 1 restores every \"test file\" from `main` (`reward/swe_exec_v2.py:99-105`; same in `swe_exec_local.py:77-83`), which for these ids means the **clean `inflect/__init__.py` overwrites the buggy branch copy** before any patch is applied. Since the gold patch touches only that file, the extracted tree is already fixed: by code reading, any applying patch that does not touch `inflect/__init__.py` (e.g. a whitespace edit to another non-test file) would get F2P all-pass and `resolved=True` (score 1.0). The harness cannot detect this because the empty-patch half never reaches pass 1 (key fact 7).\n\n### 2. Unittest isolation is broken end-to-end as shipped, not just in the wrapper\n- `verl_example.sh:11` defaults `UT_PYTHON=\"${UT_PYTHON:-python3}\"` (host interpreter) while `:12` exports `T15_UNITTEST_SIF` — so the example training config runs model code unsandboxed by default (HANDOFF.md:47-50 warns this is \"the most dangerous\" failure in the bundle).\n- Even when `UT_PYTHON` is pointed at the wrapper (preflight.sh:78-79 does so and exports `T15_UNITTEST_SIF` at :79), `_child_env` strips `T15_UNITTEST_SIF` (`reward/unittest_exec.py:66-78,88`), so the wrapper's `:?` guard fails on every call. With `+x` set, the failure is `rc=1` + plain stderr text, which the function/stdio harnesses count as **model failure** (no `__EXEC_ERROR__` marker; `unittest_exec.py:174-183,286-288`), so preflight step 4 would print `분리 실패 ... gold 0/N` rather than flagging infra. Without `+x`, it becomes `exec_error` (infra). Fix requires either forwarding the variable in `_child_env` or hard-coding the sif path in the wrapper.\n\n### 3. `measure_phat.py` loses all work on a single slow rollout\n`subprocess.run(..., timeout=3600)` at `harness/measure_phat.py:41` is **outside** the `try` (`:42-47`, which only wraps `json.loads`). A `TimeoutExpired` propagates out of `main()`, and the index is only written after the loop (`:83-85`), so every measurement in that run is discarded. Also `:73` passes each list element to `judge()` unchecked; a non-string element (e.g. a dict) raises in `extract_patch` (`patch_extract.py:117`).\n\n### 4. Contract determinism check never covers SWE rows\nRows are built unittest-first (`t15_code_harness.py:80-84`) then SWE (`:85-88`); the determinism sample is `rows[:min(5,len)]` (`:104-107`). With a non-empty unittest index and N >= 5, the five re-scored rows are all unittest rows. The threshold `same >= max(1, len//2)` (`:109`) = 2 of 5 tolerates three non-deterministic rows.\n\n### 5. SWE exec branch has no infra separation\nUnlike the unittest branch (`:147-149` skips timeout/exec_error), the SWE branch (`:161-168`) folds every `err` (`sif 없음`, `branch_extract_fail`, `extract_timeout`, `timeout`, `unknown_instance`) into `gold=False` and fails the 100% gate; there is no infra count or tolerance.\n\n### 6. Smaller items\n- `env/bootstrap_swe.sh:5` documents `JOBS=4`, but `JOBS` is never referenced (grep: only line 5); pulls are strictly sequential (`env/pull_swesmith_images.sh:29-45`).\n- `reward/swe_exec_v2.py:86` writes `model.patch` with `open(..., \"w\")` (no `encoding=`, no `newline=`), so non-ASCII patches depend on the host locale; the local backend fixes this (`swe_exec_local.py:88`). Under a genuine non-UTF-8 locale a `UnicodeEncodeError` would propagate uncaught out of `judge()` (crashing the harness; `async_wrap` would classify it `infra_other`).\n- Index consistency is fine: `t15_code_swesmith.full.jsonl` and `.learnable.jsonl` both have 751 rows with identical instance_id sets (no `unknown_instance` risk in the harness); no F2P list becomes empty after `_clean_ids`; all 751 records carry `patch_direction:\"fix\"` and `exec_backend:\"swe_smith\"`.\n- The unittest track's 20-instance sample (seed-0 shuffle of 4,640 records with a reference solution, out of 5,927) mixes `function` and `pytest` harnesses, so the pytest path (`unittest_exec.py:116-145`) is exercised in step 4.\n- `harness/math_fixture.py` is 67 lines; `CASES` spans `:13-47` (the report's line refs hold).\n"
}