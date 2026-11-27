{
 "corrections": [
  {
   "claim": "verl entry is t15_reward_dispatch.compute_score which returns only the float score; the dict (incl. infra_excluded) is returned by compute_score_dict",
   "verdict": "confirmed",
   "correction": "None. compute_score returns compute_score_dict(...)[\"score\"]; the dict path is only reachable via compute_score_dict.",
   "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_reward_dispatch.py:116-129 (compute_score_dict), :132-133 (compute_score returns [\"score\"]); verl_example.sh:51-52 (path=…/t15_reward_dispatch.py, name=compute_score)"
  },
  {
   "claim": "Dispatcher builds the key template at import time by calling the unittest scorer, which loads the index and raises RuntimeError if no t15_code_unittest*.full.jsonl is found",
   "verdict": "confirmed",
   "correction": "None. Module-level `_TPL.update(_code_template())` (:82) calls `_CODE.compute_score_dict(\"t15_unittest_impl\", \"\", \"__tpl__\", ei)` (:62-65) → t15_code_reward.compute_score_dict hits `_load_ut()` at :113 → glob at :63 → `raise RuntimeError` at :67-71 when `_UT_FULL` is empty. Re-executed with RL_INDEX_DIR=/nonexistent: RuntimeError raised.",
   "evidence": "t15_reward_dispatch.py:62-65, :80-84; t15_code_reward.py:53-71, :111-113"
  },
  {
   "claim": "Track routing: ds.startswith('t15_unittest') -> unittest_exec.judge_unittest(timeout=inst.time_limit_s or 10); else t15_code_judge.judge(timeout=900)",
   "verdict": "confirmed",
   "correction": "None. `if ds.startswith(\"t15_unittest\")` (:111) → `UT.judge_unittest(iid, solution_str, inst, timeout=float(inst.get(\"time_limit_s\") or 10))` (:120-121); else `CJ.judge(iid, solution_str, timeout=JUDGE_TIMEOUT, raw_response=solution_str)` (:124) with JUDGE_TIMEOUT = int(env T15_CODE_TIMEOUT, default 900) (:33).",
   "evidence": "t15_code_reward.py:33, :111-124"
  },
  {
   "claim": "score = base + overlong_penalty with no clamp; base = INFRA_SCORE (0.0) for infra rows else patch_score; answer_match = resolved only",
   "verdict": "confirmed",
   "correction": "None. `kind = r.get(\"err_kind\") or \"ok\"; infra = kind.startswith(\"infra_\"); base = INFRA_SCORE if infra else float(r.get(\"patch_score\") or 0.0)` (:126-128); `out[\"score\"] = base + ov[\"overlong_penalty\"]` (:150) — no min/max; `answer_match = 1.0 if r.get(\"resolved\") else 0.0` (:152). INFRA_SCORE default 0.0 (:36).",
   "evidence": "t15_code_reward.py:36, :126-128, :147-152"
  },
  {
   "claim": "score_of ladder constants: 0.00/0.05/0.10/W 0.60/GAMMA 1.5/0.85/1.00/P2P_MAX 0.75/P2P_GAMMA 1.5/floor 0.05",
   "verdict": "confirmed",
   "correction": "None. S_NO_PATCH=0.00 (:30), S_APPLY_FAIL=0.05 (:31), S_APPLIES=0.10 (:32), W_PARTIAL=0.60 (:33), GAMMA=1.5 (:34), S_F2P_ALL=0.85 (:35), S_RESOLVED=1.00 (:36), P2P_MAX=0.75 (:42), P2P_GAMMA=1.5 (:43), FLOOR_AFTER_P2P=0.05 (:44).",
   "evidence": "t15_code_judge.py:30-44"
  },
  {
   "claim": "score_of gate order: no_patch -> apply_fail -> invalid -> p2p_mult -> f2p>=1 branch (1.0 or max(0.05,0.85*mult)) -> max(0.05,(0.10+0.60*f2p^1.5)*mult)",
   "verdict": "confirmed",
   "correction": "None. Order in source: `no_patch` (:103-104) → `apply_fail` (:105-106) → `invalid` returns literal 0.0 (:107-108) → `reg = max(0, 1-p2p_frac)`, `p2p_mult = 1 - 0.75*reg**1.5` (:109-110) → `if f2p_frac >= 1.0: return 1.0 if reg <= 0 else max(0.05, 0.85*p2p_mult)` (:111-114) → `base = 0.10 + 0.60*max(0,f2p_frac)**1.5; return max(0.05, base*p2p_mult)` (:115-116). Any unknown state string falls through (no validation).",
   "evidence": "t15_code_judge.py:101-116"
  },
  {
   "claim": "Computed ladder values: f2p 0.5 -> 0.312132; f2p 1.0 & p2p 29/30 -> 0.846120; f2p 1.0 & p2p 0 -> 0.2125; (0,0) -> 0.05; f2p 3.0 -> 1.0 (no ceiling)",
   "verdict": "confirmed",
   "correction": "None. Re-executed independently: score_of('ran',0.5,1.0)=0.31213203; ('ran',1.0,29/30)=0.84612030; ('ran',1.0,0.0)=0.2125; ('ran',0.0,0.0)=0.05; ('ran',3.0,1.0)=1.0; also ('ran',1.0,1.5)=1.0, ('ran',-0.5,1.0)=0.1, ('ran',0.5,0.0)=0.078033, ('ran',1.0,0.99999)=0.85. Floor binds for f2p=0 when p2p_frac < 1-(2/3)^(2/3) ≈ 0.2369.",
   "evidence": "t15_code_judge.py:109-116; re-execution in this session (python3, RL_INDEX_DIR=/nonexistent)"
  },
  {
   "claim": "err_kind taxonomy: ok, format_no_patch, format_apply_fail, invalid_edits_tests, invalid_always_true_eq, infra_timeout, infra_env, infra_data, infra_other; infra decided by startswith('infra_')",
   "verdict": "confirmed",
   "correction": "None for `_err_kind`. All nine values re-derived from :132-149 (ok:134, format_no_patch:136, format_apply_fail:138, invalid_edits_tests:140, infra_timeout:142, infra_env:144, invalid_always_true_eq:146, infra_data:148, infra_other:149). Infra gate is `kind.startswith(\"infra_\")` at t15_code_reward.py:127. Nuance: unittest_exec.py:314 assigns infra_timeout/infra_other directly (not via _err_kind), and async_wrap.py:73 emits a tenth form `infra_other:<ExcName>` (unwired path only).",
   "evidence": "t15_code_judge.py:126-149; t15_code_reward.py:126-127; unittest_exec.py:309, :314; async_wrap.py:71-73"
  },
  {
   "claim": "_KEYS has exactly 24 keys; dispatcher adds dispatch_base_available and dispatch_none_coerced",
   "verdict": "confirmed",
   "correction": "None. `len(R._KEYS) == 24` re-executed; dispatcher `_TPL.setdefault(\"dispatch_base_available\", 0.0)` / `(\"dispatch_none_coerced\", 0.0)` at :83-84, populated in `_blank` (:89-90) and `_coerce` (:112).",
   "evidence": "t15_code_reward.py:40-50; t15_reward_dispatch.py:83-84, :87-91, :112"
  },
  {
   "claim": "patch_extract cascade order fenced_diff > fenced_any > raw_git > raw_unified > begin_patch > search_replace, last candidate wins in each stage",
   "verdict": "refuted",
   "correction": "Stage ORDER is correct (:128-131 fenced_diff/fenced_any, :133-135 raw_git, :137-139 raw_unified, :141-145 begin_patch, :147-149 search_replace). 'Last candidate wins' holds only for stages 1-5 (`fenced_diff[-1]` :129, `fenced_any[-1]` :131, `m[-1]` :135/:139/:143). Stage 6 does NOT pick the last block: `_from_search_replace` iterates every `_SR` match in the whole text, groups them by path and applies all pairs in order (:86-88, :101-104), so several blocks are merged into one synthesized diff. Also note the fenced stages scan fences with `_FENCE` once and classify each (:122-127); a ```diff fence anywhere beats a later raw `diff --git` (stage 1 checked before stage 3).",
   "evidence": "patch_extract.py:86-88, :101-104, :121-151"
  },
  {
   "claim": "search/replace synthesis silently drops non-unique/non-matching SEARCH blocks and fuzzy-resolves paths by basename (repair paths)",
   "verdict": "confirmed",
   "correction": "None. `if cur.count(s) != 1: continue` (:102-103) silently skips a pair whose search text is absent (count 0) or ambiguous (count ≥2); basename fallback `cand = [k for k in buggy_files if k.endswith(\"/\"+base) or k == base]`, used iff exactly one candidate (:94-99). Additional silent drops: unresolvable path → whole file skipped (:97-98); no-op edit → skipped (:105-106); no `buggy_files` → returns \"\" (:83-84).",
   "evidence": "patch_extract.py:83-106"
  },
  {
   "claim": "begin_patch conversion emits '@@ -0,0 +0,0 @@' which git apply (rc 128 corrupt patch) and GNU patch 2.7.6 --fuzz=5 (rc 2 malformed) both reject, contrary to the docstring",
   "verdict": "confirmed",
   "correction": "None. `out.append(\"@@ -0,0 +0,0 @@\")` at :70; docstring :53-56 claims the `patch -p1 --fuzz=5` fallback will accept it. Re-run on this host (git 2.47.3, GNU patch 2.7.6) with the exact synthesized output for `*** Update File: src/x.py / @@ def f / -a / +b`: `git apply -v --unsafe-paths` → `error: corrupt patch at line 5`, rc=128; `patch -p1 --fuzz=5 -i` → `malformed patch at line 4: --- 1,0 ----`, rc=2; file unchanged. Container tool versions: UNKNOWN (no SIF on this host). Consistent with docs/ENVIRONMENT.md:207.",
   "evidence": "patch_extract.py:52-73; shell test in scratchpad sh/t1"
  },
  {
   "claim": "touches_tests only recognises a/ and b/ prefixes; a q/ r/-prefixed patch to tests/ passes the check and git apply applies it cleanly (reward-hack bypass)",
   "verdict": "confirmed",
   "correction": "None. `_DIFF_PATH = ^diff --git a/(\\S+) b/(\\S+)` (:53) and `line.startswith(\"--- a/\") / (\"+++ b/\")` (:82) are the only path sources. Re-run: patch with `diff --git q/tests/test_a.py r/tests/test_a.py` / `--- q/…` / `+++ r/…` → touched_paths()=[] and touches_tests()=False; `git apply -v --unsafe-paths` in a non-git dir → `Applied patch tests/test_a.py cleanly.`, rc=0, file modified. See additional findings for a second bypass (C-quoted paths) that also survives the GNU `patch` fallback.",
   "evidence": "t15_code_judge.py:53, :77-98; shell test sh/t2"
  },
  {
   "claim": "git apply --unsafe-paths in the runner allows '--- a/../escaped.txt' to write outside the tree (proven on host)",
   "verdict": "confirmed",
   "correction": "None. Runner line: `git apply -v --unsafe-paths /wd/model.patch` (swe_exec_v2.py:119); local backend `[\"git\",\"-c\",\"core.autocrlf=false\",\"apply\",\"-v\",\"--unsafe-paths\"]` (swe_exec_local.py:91-92). Re-run from a `tb/` cwd with a patch `--- a/../escaped.txt` / `+++ b/../escaped.txt`: with `--unsafe-paths` → `Applied patch ../escaped.txt cleanly.` rc=0 and the parent-dir file changed; a `/dev/null`→`b/../new.txt` creation variant also succeeded; without the flag → `error: invalid path '../escaped.txt'` rc=128. GNU `patch -p1` refuses the same patch (rc=1), so the escape works only through the git-apply branch.",
   "evidence": "swe_exec_v2.py:119; swe_exec_local.py:91-92; shell test sh/t5"
  },
  {
   "claim": "swe_exec_v2 pass1 (smith): singularity exec --bind wd:/wd sif bash -c 'cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test files> | tar -x -C /wd/tb', timeout 300",
   "verdict": "confirmed",
   "correction": "None. Exact argv `[SING, \"exec\", \"--bind\", f\"{wd}:/wd\", sif, \"bash\", \"-c\", f\"cd /testbed && git archive origin/{shlex.quote(iid)} | tar -x -C /wd/tb && git archive main -- {tf_args} | tar -x -C /wd/tb\"]`, `timeout=300` (:102-106); only when `kind == \"smith\"` (:93); test_files = sorted set of `t.split(\"::\")[0]` over f2p+p2p, shlex-quoted (:99-100); rc≠0 → `branch_extract_fail: <stderr[-200:]>` (:107-108); TimeoutExpired → `extract_timeout` (:109-110); then `--bind {wd}/tb:/testbed` appended (:111).",
   "evidence": "swe_exec_v2.py:93-111"
  },
  {
   "claim": "swe_exec_v2 pass2: singularity exec --writable-tmpfs --bind wd:/wd [--bind extra] --bind wd/tb:/testbed sif bash /wd/runner.sh with timeout=900; runner does git apply [-R] -v --unsafe-paths || patch [-R] -p1 --fuzz=5 || echo PATCH_APPLY_FAIL then python -m pytest -rA --tb=no --color=no -p no:cacheprovider <ids>",
   "verdict": "confirmed",
   "correction": "None, with one precision: the `--bind {wd}/tb:/testbed` element is appended only for `kind == \"smith\"` (:111); for `gym` the binds are just `--bind wd:/wd` + SWE_EXTRA_BINDS (:90-92). argv `[SING, \"exec\", \"--writable-tmpfs\"] + binds + [sif, \"bash\", \"/wd/runner.sh\"]`, `timeout=timeout` (:127-128; 900 comes from the judge, :192 / t15_code_reward.py:33). Runner line :119 is exactly `git apply {\"-R \" if reverse else \"\"}-v --unsafe-paths /wd/model.patch 2>/dev/null || patch {\"-R \" if reverse else \"\"}-p1 --fuzz=5 -i /wd/model.patch || echo PATCH_APPLY_FAIL`, guarded by `if [ -s /wd/model.patch ]` (:118); pytest line :122 `python -m pytest -rA --tb=no --color=no -p no:cacheprovider {tests} 2>&1`. No PYTEST_DISABLE_PLUGIN_AUTOLOAD, no `--net/--containall/--cleanenv`.",
   "evidence": "swe_exec_v2.py:90-92, :111-128"
  },
  {
   "claim": "P2P capped to first 30 cleaned ids in run_one but the judge caps the raw list before cleaning; 660/751 swesmith records have >30 P2P",
   "verdict": "confirmed",
   "correction": "None. run_one: `p2p = _clean_ids(p2p)[:30]` (:78, after json-decoding a str at :76); judge: `p2p_ids = (inst.get(\"PASS_TO_PASS\") or [])[:30]` (:177, raw, no _clean_ids, no str decode). Re-counted index: swesmith full 660/751 records with >30 PASS_TO_PASS ids, r2e 0/120; 0 records store PASS_TO_PASS as a string.",
   "evidence": "swe_exec_v2.py:75-78; t15_code_judge.py:176-178; data/index/t15_code_swesmith.full.jsonl, t15_code_r2e.full.jsonl (scan this session)"
  },
  {
   "claim": "_pytest_parse strips ANSI, matches ^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\\s+(\\S+) per stripped line, last occurrence wins, requires all params PASSED; XFAIL/XPASS count as fail",
   "verdict": "confirmed",
   "correction": "None. `_ANSI = \\x1b\\[[0-9;]*m` (:46), `out = _ANSI.sub(\"\", out)` (:59); `re.match(r\"^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\\s+(\\S+)\", line.strip())` (:62); `res[m.group(2)] = m.group(1)` overwrites → last wins (:64); `matches = [s for k,s in res.items() if k == t or k.startswith(t+\"[\") or k.startswith(t+\"::\")]`, `got[t] = len(matches) > 0 and all(v == \"PASSED\" ...)` (:67-69) so XFAIL/XPASS/SKIPPED ⇒ False.",
   "evidence": "swe_exec_v2.py:46-70"
  },
  {
   "claim": "unittest pytest harness counts every PASSED/XFAIL line (not unique ids) so npass can exceed total and yield score 1.0 via stdout spoofing",
   "verdict": "confirmed",
   "correction": "Confirmed at code level; end-to-end not executable here (no pytest module on this host). `total` = count of `^\\s*def\\s+test\\w*\\s*\\(` per assertion (:121); `res = _PYTEST_CASE.findall(clean)` over the whole output with re.M (:96, :131); `npass = sum(1 for s,_ in res if s in (\"PASSED\",\"XFAIL\"))` — no dedup by id (:132); returned as `(npass, total or len(res), \"\")` (:145). Re-executed the regex on three identical `PASSED test_0.py::test_a` lines → npass=3. Then `frac = npass/total` (:317) >1 → `score_of(\"ran\", frac, 1.0)` = 1.0 (judge :111-113) while `resolved = bool(total and npass == total)` is False (:319). Shipped data has 0 parametrized / 0 `from solution import *` pytest assertions, so overcount can only come from model-controlled output.",
   "evidence": "unittest_exec.py:96, :121-123, :131-132, :145, :317-323; t15_code_judge.py:111-113"
  },
  {
   "claim": "rlimits: RLIMIT_AS/DATA=mem_mb MiB, NPROC 256, FSIZE 64MiB, setsid; child env minimal with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1; pytest run timeout is 3x per-test timeout",
   "verdict": "confirmed",
   "correction": "None. `b = mem_mb*1024*1024` applied to RLIMIT_AS and RLIMIT_DATA hard=soft (:51-56), `RLIMIT_NPROC (256,256)`, `RLIMIT_FSIZE (64<<20, 64<<20)` (:58-59), errors swallowed (:55-56, :60-61), `os.setsid()` (:62); skipped entirely if `resource` import fails (:18-21, :47-48). `_child_env`: PATH (default `/usr/bin:/bin`), HOME=cwd, TMPDIR=cwd, PYTHONDONTWRITEBYTECODE=1, PYTHONHASHSEED=0, OPENBLAS/OMP/MKL_NUM_THREADS=1, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 (:67-74) + passthrough of SYSTEMROOT/COMSPEC/TEMP/TMP/LANG/LC_ALL (:75-77). pytest `_run(..., timeout * 3, mem_mb)` (:122-123). Caveat: when UT_PYTHON is the `ut_python_sif.sh` wrapper, its `--cleanenv` (env/ut_python_sif.sh:25) discards this env dict inside the container; the image's `%environment` (env/unittest.def:35-45) re-exports PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 etc. but sets TMPDIR=/work, not cwd.",
   "evidence": "unittest_exec.py:18-21, :41-78, :122-123; env/ut_python_sif.sh:24-27; env/unittest.def:35-45"
  },
  {
   "claim": "Canary: sentinel __T15_CANARY_NEVER_EQUAL_9f3a__; function harness uses left operand of first '==' via ast (gold-on-left tests unprotected), runs only if npass>0; pytest harness runs unconditionally (contradicts REWARD_DESIGN.md:202-203)",
   "verdict": "confirmed",
   "correction": "None. SENTINEL at :202; `_canary_lhs` walks the AST (BFS via ast.walk) and returns `ast.unparse(node.left)` of the first Compare with a single Eq (:247-260); first non-None lhs across tests is used (:268); function harness gate `if npass and _run_canary(...)` (:181); pytest harness `if _run_canary(wd, \"pytest\", ...)` with no npass gate (:143). Re-executed: `_canary_lhs(\"assert 2 == f(1)\")` → `'2'`, and an `_Any`-returning `f` against tests `assert 2 == f(1)` / `assert 3 == f(2)` scored 2/2, patch_score 1.0, err_kind ok (canary evaluates `2 == SENTINEL`). REWARD_DESIGN.md:202-203 says the extra subprocess runs 'only when ≥1 pass' — true for the function harness only. See additional findings for further, fully general bypasses.",
   "evidence": "unittest_exec.py:143, :181, :202-219, :247-275; docs/REWARD_DESIGN.md:202-203; re-execution this session"
  },
  {
   "claim": "Function harness treats output starting with '__' as failure and breaks on multi-line assertions due to dedent after substitution (both proven; 0 multi-line assertions in shipped index)",
   "verdict": "confirmed",
   "correction": "None. `if rc == 0 and not out.startswith(\"__\"): npass += 1` (:178) — re-executed: correct `f` that prints `__hello` → 0/3, patch_score 0.1, err_kind ok. `textwrap.dedent(f\"\"\"…{a}…\"\"\")` (:167-172) — re-executed with `assert f(1) == 2\\nassert f(2) == 3`: dedent finds a zero-indent line so `import sys` stays indented → IndentationError → 0/1, score 0.1. Index re-scan: 0 function-harness assertions containing a newline in core (2628 instances) and ext (9902 instances).",
   "evidence": "unittest_exec.py:165-179; data/index/t15_code_unittest*.full.jsonl scan"
  },
  {
   "claim": "async_wrap._infra ignores T15_CODE_INFRA_SCORE and is not used by the verl-wired path",
   "verdict": "confirmed",
   "correction": "None. `_infra` copies `R._KEYS` (score stays the template 0.0), sets err_kind and infra_excluded=1.0 only (:50-55); INFRA_SCORE is never referenced in async_wrap.py. Grep over *.py/*.sh/*.md: the only reference to `async_wrap` outside the file itself is HANDOFF.md:225 (file listing); t15_reward_dispatch.py imports t15_code_reward directly (:44).",
   "evidence": "async_wrap.py:50-55, :58-73; t15_reward_dispatch.py:44; grep this session"
  },
  {
   "claim": "t15_code_judge._load docstring says it raises when no index found but the code has no raise (silent unknown_instance/infra_env)",
   "verdict": "confirmed",
   "correction": "None. Docstring :59-60 ('하나도 못 찾으면 예외를 낸다'); body :62-74 contains only glob/reads, no raise. `judge` then returns `_blank(\"unknown_instance\")` (:158-160) → `infra_env` (:143-144). Re-executed with RL_INDEX_DIR=/nonexistent: SWE row → err_kind infra_env, infra_excluded 1.0, no exception.",
   "evidence": "t15_code_judge.py:56-74, :143-144, :157-160"
  },
  {
   "claim": "PYTEST_DISABLE_PLUGIN_AUTOLOAD is set in unittest_exec and swe_exec_local but not in the swe_exec_v2 container runner",
   "verdict": "confirmed",
   "correction": "None. Bundle-wide grep (py/sh/md/def): unittest_exec.py:74, swe_exec_local.py:107, env/unittest.def:44 (%environment of the unittest image), HANDOFF.md:253, docs/ENVIRONMENT.md:85. swe_exec_v2.py has no occurrence; its runner (:114-123) only sources the conda env.",
   "evidence": "grep -rn PYTEST_DISABLE_PLUGIN_AUTOLOAD over sources/rl_code_v1; swe_exec_v2.py:114-123"
  },
  {
   "claim": "Routing prefix inconsistency: dispatcher uses 't15_unittest_impl', reward module uses 't15_unittest', REWARD_DESIGN.md snippet uses 't15_unittest'",
   "verdict": "confirmed",
   "correction": "None. `CODE_SOURCES = (\"t15_repo_patch\", \"t15_unittest_impl\")` (dispatch:31, used at :119); `ds.startswith(\"t15_unittest\")` (reward:111); `if ds.startswith((\"t15_repo_patch\", \"t15_unittest\")):` (REWARD_DESIGN.md:242).",
   "evidence": "t15_reward_dispatch.py:31, :119; t15_code_reward.py:111; docs/REWARD_DESIGN.md:242"
  },
  {
   "claim": "Full env-var list with defaults: T15_MAXRESP 15360, T15_DIR, RL_INDEX_DIR, T15_OVERLONG_BUFFER 0, T15_OVERLONG_PENALTY 1.0, T15_CODE_TIMEOUT 900, T15_CODE_INFRA_SCORE 0.0, SWE_EXEC_DIR, SWE_BACKEND, SINGULARITY_BIN, SWE_DOCKER_ENV /scratch/rl/docker-env, SWE_RUN_DIR, SWE_EXTRA_BINDS, UT_TIMEOUT 10, UT_MEM_MB 512, UT_PYTHON, SWE_LOCAL_RUN_DIR, SWE_LOCAL_REPO, T15_CODE_CONCURRENCY 24, T15_CODE_SAMPLE_TIMEOUT 1200, SWE_RUN_TTL_SEC 7200, N 12, T01_SYMPY_MAX_LEN 200",
   "verdict": "confirmed",
   "correction": "None. Every name/default re-checked against `grep -n \"os.environ\"` (no `getenv`/`environ[` besides the passthrough loop): dispatch:32 (15360), :34 (T15_DIR); reward:29 (RL_INDEX_DIR → <reward>/../data/index), :30, :31 (0), :32 (1.0), :33 (900), :36 (0.0); judge:20 (SWE_EXEC_DIR), :46, :184 (SWE_BACKEND == \"local\"); swe_exec_v2:21-23 (SINGULARITY_BIN → which apptainer → which singularity → /apps/…/4.3.4/bin/singularity), :24, :25 ({D}/_run2), :91; unittest:23 (10), :24 (512), :25, :67 (PATH default /usr/bin:/bin), :75-77 passthrough; swe_exec_local:28, :29 (build/_run_local), :47; async_wrap:33 (24), :34 (1200), :35 (7200), :86-87, :120 (N=12); math/t01_math_reward.py:44-46, :49 (200). T15_UNITTEST_SIF is read only by env/ut_python_sif.sh:19 (and exported by verl_example.sh:12).",
   "evidence": "grep -n os.environ over reward/*.py and reward/math/t01_math_reward.py (this session); env/ut_python_sif.sh:19; verl_example.sh:10-16"
  }
 ],
 "additional_findings": "All paths relative to /scratch/r919a03/code_verl_test/sources/rl_code_v1/. Everything marked \"proven\" was re-executed in this session (host: git 2.47.3, GNU patch 2.7.6, python3.9, no pytest module, no SIF image).\n\n1. Canary is trivially bypassable (major, missed). The defense is a single fixed-string equality probe (`_v == SENTINEL` / `SENTINEL == _v`, reward/unittest_exec.py:215; `o == S`, :232). Proven with the function harness on tests `f(1)==2, f(2)==3, f(3)==99`:\n   - `class _Any: def __eq__(self,o): return not isinstance(o, str)` + `def f(x): return _Any()` → 3/3, patch_score 1.0, err_kind ok.\n   - `__eq__` returning False only for strings starting with `__T15` → 3/3, score 1.0.\n   - honest on the first assertion's exact input, `_Any()` elsewhere (`return 2 if x == 1 else _Any()`) → 3/3, resolved True, score 1.0 — because `_run_canary` evaluates only the FIRST assertion's lhs (:268).\n   - gold-on-left `assert 2 == f(1)` + `_Any` → 2/2, score 1.0 (canary lhs is the literal `2`).\n   REWARD_DESIGN.md:186-197 presents this as a behavioural check that \"정직한 값은 False, 거짓말하는 __eq__ 는 True\". Only the naive always-True `__eq__` is caught. Note also the docs' verbatim snippet (REWARD_DESIGN.md:168-172, module-level `__getattr__` only) does not trigger the canary on the function harness at all: under `exec(open('_sol.py').read(), globals())` (:170) module-level `__getattr__` has no effect, `f` is a NameError, 0/3 → npass=0 → canary skipped → score 0.10 / err_kind ok. The report's \"proven caught\" run added `def f(x): return _Any()` (data/processed/analysis/verify_reward.py:113).\n\n2. Second `touches_tests` bypass that survives the GNU patch fallback (missed). C-style quoted paths — `diff --git \"a/tests/test_a.py\" \"b/tests/test_a.py\"`, `--- \"a/tests/test_a.py\"`, `+++ \"b/tests/test_a.py\"` — yield `touched_paths()==[]`, `touches_tests()==False` (regex :53 requires `a/` right after `diff --git `; :82 requires the literal prefix `--- a/`). Proven: `git apply -v --unsafe-paths` rc=0 (\"Applied patch tests/test_a.py cleanly\") and `patch -p1 --fuzz=5` rc=0, both modifying tests/test_a.py. (The q/ r/ variant in the report is also applied by GNU patch, but the quoted variant is the standard git output form for paths with special characters.)\n\n3. `_TESTISH` gaps (reward/t15_code_judge.py:51-52): `pytest.ini`, `.pytest.ini`, `tox.ini`, `setup.py`, `noxfile.py` are NOT matched (proven: regex only has `(pytest|tox|setup)\\.cfg$` and `pyproject\\.toml$`). `pytest.ini` is a pytest configuration file, so config-driven manipulation of the run is not blocked by this filter even though `pytest.cfg`/`tox.cfg` (rare names) are. `tests/__init__.py` is blocked (dir rule).\n\n4. swe_exec_v2.py contains no `encoding=` argument at all (grep): `open(f\"{wd}/model.patch\",\"w\").write(...)` (:86), `test.patch` (:88), `runner.sh` (:124), `out.log` (:132) and both `subprocess.run(..., text=True)` calls (:102-106, :126-128) use the locale codec. docs/ENVIRONMENT.md:205 states the `encoding=\"utf-8\", errors=\"replace\"` fix was applied to \"전 호출\" (all calls) — false for this file (swe_exec_local.py:39-41, :88, :93-94, :111-113 do have it). Under a C/POSIX locale a non-ASCII patch raises UnicodeEncodeError at :86.\n\n5. No exception guard / per-sample timeout on the wired path (implicit in the report, not stated). `judge()` (t15_code_judge.py:152-214), `compute_score_dict` (t15_code_reward.py:105-153) and the dispatcher (t15_reward_dispatch.py:116-129) have no try/except; any exception from run_one (e.g. `json.loads` at swe_exec_v2.py:75-76, `mkdtemp` OSError :85, UnicodeEncodeError :86) or from `w[\"sif\"]` (judge:192) propagates to verl. Only async_wrap.py:66-73 catches, and it is not wired. Worst-case synchronous latency for one SWE sample is 300 s (:106) + 900 s (:128).\n\n6. verl_example.sh:11 defaults `UT_PYTHON=\"${UT_PYTHON:-python3}\"`, i.e. the host interpreter, while exporting `T15_UNITTEST_SIF` (:12) that only the wrapper reads. With that default, model code from the unittest track runs on the training node with rlimits only — unittest_exec.py:12-14 and HANDOFF.md:44-47 say this is \"no isolation\". preflight.sh:78 and HANDOFF.md:44 use the wrapper; the example script does not.\n\n7. Timeout kill scope: `subprocess.run(timeout=…)` (unittest_exec.py:86-88) kills only the direct child; `os.setsid()` (:62) creates a new session but no `killpg` is issued, so grandchildren (the apptainer starter/python3 under the wrapper, or anything the model code spawns) can outlive a `__TIMEOUT__`. The same applies to swe_exec_v2.py:126-131 (singularity process killed, container payload not explicitly).\n\n8. `RLIMIT_NPROC=256` (unittest_exec.py:58) is a per-real-uid task limit under Linux setrlimit(2), not a per-sandbox one: it counts every thread of the grading user on the node. Fork failures that occur after exec (e.g. inside the apptainer wrapper, or a solution using multiprocessing) surface as `rc != 0` and are counted as ordinary test failures (:178), not as `spawn_fail`, so `_infra_guard` (:278-288) cannot recognise them. On this host the uid currently has 70 tasks (`ulimit -u` 4096); on a training node running verl/ray workers the count is UNKNOWN but plausibly >256. Whether apptainer itself starts under RLIMIT_AS=512 MiB is also UNKNOWN (HANDOFF.md:200: wrapper never executed).\n\n9. Cheap infra-exclusion escape on the pytest harness (extends report item 22): a solution.py that calls `os._exit(0)` at import produces empty output → `res == []`, `_PYTEST_BROKEN` no match, `_PYTEST_RAN` no match → `\"exec_error\"` (unittest_exec.py:133-141) → `infra_other`, `infra_excluded=1.0` (:312-316, t15_code_reward.py:127-128,:143), i.e. the row is excluded rather than scored 0.10, without waiting for the 30 s timeout. This hinges on pytest printing nothing before collection under `-q --tb=no` (:122-123); not executable here (pytest absent) — UNKNOWN whether a header line is emitted that would match `_PYTEST_RAN` (:102).\n\n10. Index facts the report did not state (re-scanned this session): r2e 0/120 records have >30 P2P; `exec_backend` values are exactly {\"swe_smith\"} (751) and {\"r2e_gym\"} (120); learnable and full id sets are identical for both SWE indexes (751/751, 120/120) and every learnable row has a `sif` key; core∩ext unittest ids = 0, so the later-file-overrides order of `_load_ut` (t15_code_reward.py:63-66) is moot; pytest-harness assertions contain 0 `parametrize`, 0 `from solution import *`, 0 `async def test` (so the `def test` counter at unittest_exec.py:121 matches collected tests for shipped data). Canary-lhs node types chosen by `_run_canary` for function instances: core Call 2538 / Attribute 62 / none 26 / Subscript 1 / ListComp 1; ext Call 9467 / Attribute 233 / none 161 / Subscript 25 / Name 5 / BinOp 5 / List 3 / ListComp 2 / Compare 1 (the report's \"3 literal lhs\" are the 3 `List`; the 5 `Name` cases likely evaluate to NameError → CANARY_SKIP at :212-213).\n\n11. Under the shipped wrapper `--cleanenv` (env/ut_python_sif.sh:25) the entire `_child_env` dict (unittest_exec.py:66-78) is dropped; the image `%environment` (env/unittest.def:35-45) re-supplies PYTHONDONTWRITEBYTECODE/PYTHONHASHSEED/thread limits/PYTEST_DISABLE_PLUGIN_AUTOLOAD but sets `TMPDIR=/work` (not cwd) and `HOME` is unmounted (`--no-home`). Determinism/isolation therefore depends on the image, not on the Python code — a doc/code split worth noting since unittest_exec.py:71-74 presents the env var as its own defense.\n\n12. Minor precision on report items: `score_of(\"invalid\")` returns a literal `0.0`, not a named constant (t15_code_judge.py:108); for `kind == \"gym\"` pass 2 has no `/testbed` bind (swe_exec_v2.py:111 is smith-only); prompts in sample.jsonl (one unittest row, one SWE row inspected) contain only the problem/issue statement — no assertions or F2P ids — so attacks that need test knowledge (finding 1, third bullet) must be learned rather than read."
}