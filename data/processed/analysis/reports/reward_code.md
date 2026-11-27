# Code map — `rl_code_v1/reward/` (verifier / reward path)

Base path for all citations below: `/scratch/r919a03/code_verl_test/sources/rl_code_v1/` (abbreviated `R/` = `reward/`, `D/` = `docs/`). Every reward file was read in full. Empirical checks were run read-only with the script `/scratch/r919a03/code_verl_test/data/processed/analysis/verify_reward.py` (imports the modules with `RL_INDEX_DIR=/nonexistent`) plus shell tests in the session scratchpad (git 2.47.3, GNU patch 2.7.6, GNU tar 1.34, no `pytest` module on this host, `singularity` present at `/apps/applications/singularity/4.3.4/bin/singularity`). Anything not derivable from the files/experiments is marked UNKNOWN.

---

## 1. Call graph — verl entry → subprocess

### 1.0 Entry and dispatch (both tracks)

```
verl custom_reward_function  (verl_example.sh:51-52: path=R/t15_reward_dispatch.py, name=compute_score)
└─ t15_reward_dispatch.compute_score(ds, sol, gt, extra_info)            R/t15_reward_dispatch.py:132-133
   └─ compute_score_dict(...)                                              :116-129
      ├─ out = _blank()  (template = union of base-dispatcher keys + code keys + 2 dispatch keys)   :87-91, :80-84
      ├─ if ds.startswith(("t15_repo_patch","t15_unittest_impl")):        :31, :119
      │     d = t15_code_reward.compute_score_dict(...)                    :120
      ├─ elif _BASE (T15_DIR/t15_reward_multi.py loaded at import):        :46-55, :121-122
      │     d = _BASE.compute_score_dict(...)
      ├─ else: raise RuntimeError                                          :123-127
      └─ out.update(d); return _coerce(out)                                :128-129, :94-113
```

Import-time side effects of the dispatcher: it builds the key template by *calling* `t15_code_reward.compute_score_dict("t15_unittest_impl", "", "__tpl__", …)` (`:62-65`), which triggers `_load_ut()` (`R/t15_code_reward.py:113`) → glob-reads every `t15_code_unittest*.full.jsonl` under `RL_INDEX_DIR` (`:63-66`) and **raises RuntimeError if none found** (`:67-71`). So a wrong `RL_INDEX_DIR` fails at import, not per-row.

`compute_score` returns only `["score"]` (a float) (`R/t15_reward_dispatch.py:133`). All other keys (`infra_excluded`, `err_kind`, …) leave the process only if the caller uses `compute_score_dict`.

`async_wrap.py` (`score_one`/`score_batch`, `R/async_wrap.py:58-78`) wraps `t15_code_reward.compute_score_dict` in a `ThreadPoolExecutor(MAX_CONCURRENCY)` + `asyncio.Semaphore` + `wait_for(SAMPLE_TIMEOUT)`; on timeout/exception it returns `_infra(...)` (`:50-55`). Nothing else in the bundle imports it (grep: only `HANDOFF.md:225` mentions it); it is not on the verl-wired path.

### 1.1 Code reward layer (both tracks)

```
t15_code_reward.compute_score_dict(ds, sol, gt, ei)                        R/t15_code_reward.py:105-153
├─ iid = str(ei.instance_id or ground_truth or "")                         :108
├─ if ds.startswith("t15_unittest"):  track="unittest"                     :111-121
│     _load_ut(); inst=_UT_FULL[iid]  (None → synthetic r{err:"unknown_instance", err_kind:"infra_env"})   :113-118
│     r = unittest_exec.judge_unittest(iid, sol, inst, timeout=float(inst.time_limit_s or 10))            :120-121
└─ else: track="swe_patch"; r = t15_code_judge.judge(iid, sol, timeout=JUDGE_TIMEOUT(900), raw_response=sol)   :123-124
then: kind=r.err_kind or "ok"; infra=kind.startswith("infra_"); base = INFRA_SCORE if infra else r.patch_score    :126-128
      metrics (:130-145) ; ov=_overlong(base, ei) (:147, :86-102); score = base + ov.overlong_penalty (:150);
      answer_match = 1.0 iff r.resolved (:152); every value passed through _clean() (:153, :74-83)
```

### 1.2 SWE track (`t15_repo_patch`)

```
t15_code_judge.judge(instance_id, patch_str, timeout=900, buggy_files=None, raw_response)      R/t15_code_judge.py:152-214
├─ _load(): glob t15_code_swesmith*/t15_code_r2e* .learnable.jsonl → _IDX, .full.jsonl → _FULL   :56-74 (no raise if empty)
├─ unknown iid → _blank("unknown_instance")                                                        :158-160
├─ buggy_files = json.loads(inst.buggy_files) if str                                               :162-169
├─ patch, fmt = patch_extract.extract_patch(text, buggy_files)                                     :171-172   (§4)
├─ empty → _blank("empty_patch", fmt)                                                              :173-174
├─ p2p_ids = PASS_TO_PASS[:30]; touches_tests(patch, f2p+p2p) → _blank("patch_touches_tests", fmt, "invalid") + touched_files   :176-181
├─ backend = inst.exec_backend (default "swe_smith")                                               :183
│   ├─ "local" or env SWE_BACKEND=local → swe_exec_local.run_one_local(inst, patch, timeout=min(timeout,300), reverse=False)   :184-187
│   └─ else run_one("smith" if backend=="swe_smith" else "gym", inst, patch, timeout, sif=_IDX[iid]["sif"], reverse=False)   :189-192
│         (run_one is None when swe_exec_v2 import failed → _blank("sif exec 불가: …") → infra_env)  :23-27, :189-190
├─ err && err != "patch_apply_fail" → _blank(err, fmt, "no_patch") with patch_score forced 0.0      :194-198
├─ err == "patch_apply_fail" → _blank(..., "apply_fail") + touched_files                            :199-202
└─ fractions: f2p_frac = n_f2p/t_f2p (0.0 if t_f2p==0); p2p_frac = n_p2p/t_p2p (1.0 if t_p2p==0); patch_score = score_of("ran", …)   :204-214

swe_exec_v2.run_one(kind, inst, patch_str, timeout, sif, reverse)          R/swe_exec_v2.py:72-146
├─ subprocess.run([SING,"exec","--bind",f"{wd}:/wd", sif,"bash","-c", "cd /testbed && git archive … | tar … && git archive main -- … | tar …"], timeout=300)   :102-106   (smith only, pass 1)
└─ subprocess.run([SING,"exec","--writable-tmpfs", *binds, sif,"bash","/wd/runner.sh"], timeout=timeout)   :126-128   (pass 2)
      runner.sh → git apply / patch / python -m pytest -rA …                                       :114-123
```

### 1.3 Unit-test track (`t15_unittest_impl`)

```
unittest_exec.judge_unittest(iid, solution_str, inst, timeout)             R/unittest_exec.py:296-323
├─ code = extract_code(solution_str)  (empty → err "no_code", err_kind "format_no_patch", score 0.0)   :298-303, :30-38
├─ npass, total, err = run_tests(code, inst, timeout)                                                 :304, :106-183
│   ├─ harness "pytest": write solution.py + test_{i}.py; _run([PY,"-m","pytest","-rA","--tb=no","--color=no","-p","no:cacheprovider","-q",wd], wd, timeout*3, mem_mb)   :116-123
│   │      then _run_canary(wd,"pytest",…) → _run([PY,"_canary.py"], wd, timeout, mem_mb)            :143, :263-275
│   ├─ harness "stdio":  write main.py; per test _run([PY,"main.py"], wd, timeout, mem_mb, stdin=t.stdin)   :147-160
│   └─ harness "function" (default): write _sol.py; per assertion write _t.py and _run([PY,"_t.py"], wd, timeout, mem_mb)   :163-179
│          if npass>0 → _run_canary(wd,"function",…)                                                  :181-182
│   _run = subprocess.run(args, cwd, input, capture_output, text, timeout, preexec_fn=_limits(mem_mb), env=_child_env(cwd), encoding="utf-8", errors="replace")   :81-93
├─ err "canary_cheat" → err_kind "invalid_always_true_eq", state "invalid", score 0.0                 :305-311
├─ err "timeout"/"exec_error" → err_kind "infra_timeout"/"infra_other", state "no_patch", score 0.0    :312-316
└─ else frac=npass/total (0.0 if total==0); resolved = total and npass==total; patch_score = t15_code_judge.score_of("ran", frac, 1.0)   :317-323
```

`PY` = `UT_PYTHON` or `sys.executable` (`:25`); in production it is meant to be `env/ut_python_sif.sh`, which `exec`s `apptainer exec --no-home --cleanenv --net --network=none --bind "$PWD" --pwd "$PWD" $T15_UNITTEST_SIF python3 "$@"` (`env/ut_python_sif.sh:24-27`).

---

## 2. Reward ladder `score_of()` — exact reproduction

Constants (`R/t15_code_judge.py:30-44`):

| name | value | line |
|---|--:|--|
| `S_NO_PATCH` | 0.00 | :30 |
| `S_APPLY_FAIL` | 0.05 | :31 |
| `S_APPLIES` | 0.10 | :32 |
| `W_PARTIAL` | 0.60 | :33 |
| `GAMMA` | 1.5 | :34 |
| `S_F2P_ALL` | 0.85 | :35 |
| `S_RESOLVED` | 1.00 | :36 |
| `P2P_MAX` | 0.75 | :42 |
| `P2P_GAMMA` | 1.5 | :43 |
| `FLOOR_AFTER_P2P` | 0.05 | :44 |

Pseudocode (`:101-116`, gates in source order):

```
score_of(state, f2p_frac, p2p_frac):
    if state == "no_patch":   return 0.00                       # :103-104
    if state == "apply_fail": return 0.05                       # :105-106
    if state == "invalid":    return 0.0                        # :107-108
    # any other state string (incl. "ran") falls through — no validation
    reg      = max(0.0, 1.0 - p2p_frac)                         # :109
    p2p_mult = 1.0 - 0.75 * reg ** 1.5                          # :110
    if f2p_frac >= 1.0:                                         # :111
        if reg <= 0.0: return 1.00                              # :112-113  resolved
        return max(0.05, 0.85 * p2p_mult)                       # :114      F2P all, regression
    base = 0.10 + 0.60 * max(0.0, f2p_frac) ** 1.5              # :115
    return max(0.05, base * p2p_mult)                           # :116
```

Notes proven by execution: no ceiling clamp (`p2p_frac=1.5` → reg=0 → 1.0; `f2p_frac=3.0` → 1.0); negative `f2p_frac` clamps to 0 (`-0.5` → 0.10); the floor 0.05 only binds in the `base` branch when `0.10·p2p_mult < 0.05` i.e. `p2p_frac < ≈0.237` (f2p=0, p2p_frac 0.2 → 0.05; p2p_frac 0.5 → 0.0735). Discontinuity at `p2p_frac==1.0`: `(1.0, 0.99999)` → 0.85 vs `(1.0, 1.0)` → 1.0.

Computed values (match `D/REWARD_DESIGN.md:22-31` and `HANDOFF.md:128-133`): f2p 0.2→0.153666, 0.5→0.312132, 0.8→0.529325, 0.9→0.612289, 1.0/p2p 29/30→0.846120, 27/30→0.829840, 15/30→0.624610, 0/30→0.212500; (0.5, p2p 0)→0.078033; (0, 0)→0.050. Counterfactual `P2P_MAX=0.60` gives 0.34 as the comment claims (`:40-41`).

Wrapper around the ladder (`R/t15_code_reward.py:126-153`):

```
kind  = r.err_kind or "ok"; infra = kind.startswith("infra_")              # :126-127
base  = INFRA_SCORE (env, default 0.0) if infra else float(r.patch_score or 0.0)   # :128
ov    = _overlong(base, ei)     # `score` argument is unused inside          # :86-102, :147
score_before_overlong = base; score = base + ov.overlong_penalty            # :149-150   (no clamp; also applied to infra rows)
answer_match = 1.0 iff r.resolved                                            # :152
```

`_overlong` (`:86-102`): `rl = ei.valid_response_length`, `ml = int(ei.max_response_length or T15_MAXRESP)`; `at_response_limit = rl is not None and ml and rl >= ml`; if `rl is not None and ml and OVERLONG_BUFFER > 0`: `exceed = rl - (ml - OVERLONG_BUFFER)`; if `exceed > 0`: `frac = min(1, exceed/OVERLONG_BUFFER)`, `pen = -frac * OVERLONG_PENALTY`. Default buffer 0 → penalty always 0, `overlong_active=0`. With `T15_OVERLONG_BUFFER=1024`, ml=15360: rl 14336→0, 14848→−0.5, 15360→−1.0; an `infra_env` row at rl=15360 returns `score=-1.0` (proven).

The unit-test track calls `score_of("ran", frac, 1.0)` (`R/unittest_exec.py:323`), so P2P terms are inert there and the ladder reduces to `0.10 + 0.60·frac^1.5`, 1.0 when `frac >= 1`.

---

## 3. `err_kind` taxonomy and `_KEYS`

`_err_kind(err)` (`R/t15_code_judge.py:126-149`) plus the other producers:

| err_kind | produced from | infra (excluded)? | line |
|---|---|---|---|
| `ok` | `err==""` ; ran rows | no | judge:133-134, :210; unittest:321 |
| `format_no_patch` | `empty_patch`, `no_patch`; unittest `no_code` | no (model) | judge:135-136; unittest:300 |
| `format_apply_fail` | `patch_apply_fail` | no | judge:137-138 |
| `invalid_edits_tests` | `patch_touches_tests` | no | judge:139-140 |
| `invalid_always_true_eq` | `canary_cheat` | no | judge:145-146; unittest:309 |
| `infra_timeout` | `timeout`, `extract_timeout`; unittest pytest-run `timeout`; async_wrap sample timeout | **yes** | judge:141-142; unittest:314; async_wrap:71 |
| `infra_env` | `sif …` (incl. `sif 없음:`/`sif exec 불가:`), `branch_extract_fail…`, `unknown_instance` | yes | judge:143-144; reward:116 |
| `infra_data` | `no_valid_f2p` | yes | judge:147-148 |
| `infra_other` | any other err (e.g. `local_repo 없음:`, `test_restore_fail:`), unittest `exec_error`, async_wrap `infra_other:<ExcName>` | yes | judge:149; unittest:314; async_wrap:73 |

Infra decision is purely `kind.startswith("infra_")` (`R/t15_code_reward.py:127`); infra rows get `score=INFRA_SCORE` (default 0.0) and `infra_excluded=1.0` (`:128, :143`); the exclusion itself is left to the caller (`HANDOFF.md:137`).

`_KEYS` (`R/t15_code_reward.py:40-50`, 24 keys, verified count):

| key | meaning (from code) |
|---|---|
| `score` | `base + overlong_penalty` (:150) |
| `answer_match` | 1.0 iff `r.resolved` (:152) — never partial |
| `score_before_overlong` | `base` (:149) |
| `code_resolved` | 1.0 iff `r.resolved` (:133) |
| `code_partial` | `r.partial` = f2p fraction (:134; judge:211; unittest:321) |
| `code_n_f2p` / `code_t_f2p` | F2P passed / total (:135) |
| `code_n_p2p` / `code_t_p2p` | P2P passed / total (capped 30) (:136) |
| `code_p2p_regressed` | `max(0, t_p2p − n_p2p)` (:137) |
| `code_touched_files` | `len(touched_paths(patch))` — set only for invalid/apply_fail/ran SWE rows (:138; judge:180, :201, :214); always 0 on unittest track |
| `fmt_extracted` | 0.0 iff `err_kind=="format_no_patch"`, else 1.0 (:140) — so 1.0 even for `unknown_instance` (proven) |
| `fmt_applied` | 1.0 iff `r.state=="ran"` (:141) |
| `fmt_invalid_edit` | 1.0 iff `err_kind=="invalid_edits_tests"` (:142) |
| `infra_excluded` | 1.0 iff infra (:143) |
| `err_kind` | as above (:144) |
| `patch_fmt` | extractor path (`none/fenced_diff/fenced_any/raw_git/raw_unified/begin_patch/search_replace`) or `"code"` on unittest track (:144; patch_extract:27-28; unittest:310,315,322) |
| `track` | `"unittest"` or `"swe_patch"` (:112, :123) |
| `overlong_penalty`, `overlong_fraction`, `overlong_active`, `at_response_limit`, `resp_tokens`, `resp_limit` | from `_overlong` (:99-102) |

Dispatcher adds `dispatch_base_available` and `dispatch_none_coerced` (`R/t15_reward_dispatch.py:83-84, :89-91, :112`) → 26 keys when the base dispatcher is absent. `_clean` maps bool→1.0/0.0, NaN/inf→0.0, non-scalar→0.0, str passthrough (`R/t15_code_reward.py:74-83`, proven). `_coerce` in the dispatcher lets `bool` pass unchanged (`:104-105`) and resets None/NaN/inf/non-scalars to the template default, counting them (`:106-112`).

---

## 4. `patch_extract.extract_patch(solution_str, buggy_files=None) -> (patch, fmt)`

Pre-normalisation: `"\r\n"→"\n"` only (`R/patch_extract.py:117`); blank → `("", "none")` (`:118-119`). Cascade, in this order, first stage with a hit wins:

| # | stage | regex / rule | candidate selection | lines |
|--:|---|---|---|--|
| 1 | `fenced_diff` | `_FENCE = ```[ \t]*(\w*)[ \t]*\r?\n(.*?)``` ` with lang ∈ {diff, patch} (case-insensitive) | **last** such fence (`fenced_diff[-1]`) | :30, :121-129 |
| 2 | `fenced_any` | any other fence whose body matches `_DIFF_SIG = ^(diff --git \|--- \|\+\+\+ \|@@ )` (multiline) | last | :31, :126-131 |
| 3 | `raw_git` | `_GIT_HDR = ^diff --git ` | text from the **last** header to end of response (trailing prose included) | :32, :133-135 |
| 4 | `raw_unified` | `_UNI_HDR = ^--- (?:a/\|/dev/null)` | from last header to end | :33, :137-139 |
| 5 | `begin_patch` | `_BEGIN = \*\*\* Begin Patch\r?\n(.*?)\*\*\* End Patch` → `_from_begin_patch` | last block; used only if conversion non-empty | :34, :52-73, :141-145 |
| 6 | `search_replace` | `_SR` (`### path` / `<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE`) → `_from_search_replace(text, buggy_files)` | all blocks in the whole text, grouped by path, applied in order | :35-39, :76-112, :147-149 |
| — | `none` | | | :151 |

Note that stage 1 beats stage 3 even when the raw diff appears later in the text (proven: fenced_diff then raw `diff --git` → fenced_diff). The `<solution>` tag named in the docstring/docs is not part of `_SR` — the regex matches anywhere.

Normalisation `_norm` (`:42-45`): CRLF/CR→LF, strip leading/trailing `\n` only, append exactly one `\n`; empty → `""`. A fence using lone `\r` line endings is not matched (`\r?\n` requires `\n`) → `none` (proven).

`_from_begin_patch` (`:52-73`): for each `*** (Update|Add|Delete) File: path` emits `diff --git a/p b/p`, `--- a/p`, `+++ b/p`; every line starting with `@@` is replaced by the literal `@@ -0,0 +0,0 @@`; other lines are copied verbatim (including `*** End of File`). Add/Delete files still get `--- a/p`/`+++ b/p` (not `/dev/null`).

`_from_search_replace` (`:76-112`): returns `""` without `buggy_files`; path lookup exact, else **basename fuzzy match** if exactly one key ends with `/basename` or equals it (`:93-99`); each (search, replace) pair applied with `str.replace(s, r, 1)` only if `cur.count(s) == 1`, otherwise **silently skipped** (`:101-104`); unchanged file skipped (`:105-106`); `difflib.unified_diff(n=3, fromfile=a/p, tofile=b/p)` prefixed with `diff --git a/p b/p` (`:107-111`).

**Repair / hacking-risk points in the extractor**

1. *Silent partial application of S/R blocks* (`:102-103`): a response with one non-matching and one matching block yields a diff of only the matching edit (proven: "s/r one bad one good" → diff with only `return 20`). The model is rewarded for a partially-applied intent; there is no signal that a block was dropped.
2. *Basename fuzzy path resolution* (`:94-99`): `### x.py` resolves to `src/x.py` (proven). A path the model got wrong is repaired.
3. *Fabricated hunk header* `@@ -0,0 +0,0 @@` (`:70`) with the docstring claim that `patch -p1 --fuzz=5` will accept it (`:53-56`). **Proven false on this host**: `git apply` → `error: corrupt patch at line 5` (rc 128), GNU patch 2.7.6 → `malformed patch at line 4` (rc 2). So `begin_patch` currently always lands in `apply_fail` (0.05). Container tool versions: UNKNOWN.
4. *Trailing prose kept in `raw_git`/`raw_unified`* (`:135, :139`) — relies on `git apply`/`patch` tolerance (not tested here).
5. Downstream, `patch -p1 --fuzz=5` (`R/swe_exec_v2.py:119`) itself is a repair step: hunks with wrong context/offsets are accepted with fuzz 5; a partially applying patch (hunk 1 ok, hunk 2 fails) leaves the tree modified but is reported as `PATCH_APPLY_FAIL` (proven: rc 1 with file changed) — harmless for scoring because the marker short-circuits before parsing (`:133-135`).

---

## 5. `swe_exec_v2.run_one` — exact command sequence

Setup (`R/swe_exec_v2.py:72-92`): `f2p`/`p2p` json-decoded if str (`:75-76`); `_clean_ids` (`:33-44`: drop ids without `::`, truncate `x[` without closing `]` to function level, dedupe preserving order); `p2p = cleaned[:30]` (`:78`); `not f2p` → `{"err":"no_valid_f2p"}` (`:79-80`); `sif = sif or _sif(kind, iid)` where `_sif` returns `None` for smith and `f"{D}/swe_gym/{iid.replace('__','_1776_').lower()}.sif"` for gym (`:27-31`); missing file → `err="sif 없음: <sif>"` (`:82-83`); `wd = mkdtemp(dir=SWE_RUN_DIR, prefix=iid[:40]+".")` (`:84-85`); `model.patch` written (no encoding/newline args) (`:86`); gym also writes `test.patch = inst.test_patch or ""` (`:87-88`); `tests = " ".join(shlex.quote(t) for t in f2p + p2p)` (`:89`); binds `--bind {wd}:/wd` + one `--bind X` per comma-separated `SWE_EXTRA_BINDS` entry (`:90-92`).

**Pass 1 (smith only; `:93-111`)** — read-only container, timeout 300 s:

```
[SING, "exec", "--bind", f"{wd}:/wd", sif, "bash", "-c",
 "cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test_files…> | tar -x -C /wd/tb"]
```
`test_files = sorted({t.split("::")[0] for t in f2p + p2p})`, shlex-quoted (`:99-100`). rc≠0 → `err="branch_extract_fail: "+stderr[-200:]` (`:107-108`); `TimeoutExpired` → `err="extract_timeout"` (`:109-110`). Then `--bind {wd}/tb:/testbed` is appended (`:111`). Because `/wd/tb` is a `git archive` extraction it has no `.git`; `git apply` in pass 2 therefore runs in "better GNU patch" mode.

**Pass 2 (`:112-131`)** — `[SING, "exec", "--writable-tmpfs", *binds, sif, "bash", "/wd/runner.sh"]`, timeout = `timeout` param (900 from the judge). No `--net/--network=none`, `--containall`, `--cleanenv`, `--no-home` flags are passed (contrast the unittest wrapper `env/ut_python_sif.sh:25`). Host cwd/env inherited (no `cwd=`/`env=` in `subprocess.run`).

`runner.sh` (`:114-123`, verbatim structure):

```bash
#!/bin/bash
set -x
source /opt/miniconda3/bin/activate testbed 2>/dev/null || export PATH=/opt/miniconda3/envs/testbed/bin:$PATH
cd /testbed
if [ -s /wd/model.patch ]; then
  git apply [-R ]-v --unsafe-paths /wd/model.patch 2>/dev/null || patch [-R ]-p1 --fuzz=5 -i /wd/model.patch || echo PATCH_APPLY_FAIL
fi
<gym: git apply -v /wd/test.patch 2>/dev/null || patch -p1 --fuzz=5 -i /wd/test.patch ; smith: true>
python -m pytest -rA --tb=no --color=no -p no:cacheprovider <quoted F2P… P2P…> 2>&1
```
`-R` is inserted into both `git apply` and `patch` when `reverse=True` (`:119`); the judge always passes `reverse=False` (`R/t15_code_judge.py:187, :192`); only the `__main__` smoke uses `reverse=True` for smith gold (`:156`). `PYTEST_DISABLE_PLUGIN_AUTOLOAD` is **not** set here. Gym `test.patch` apply failure produces no marker (`:112-113`).

Post-processing: `out = r.stdout + r.stderr` (`:129`); `TimeoutExpired` → `err="timeout"` (`:130-131`); `out.log` written (`:132`); `"PATCH_APPLY_FAIL" in out` → `err="patch_apply_fail"` + `log_tail=out[-1500:]` (`:133-135`).

**Parser `_pytest_parse(out, test_ids)` (`:49-70`)**: `_ANSI = \x1b\[[0-9;]*m` stripped first (`:46, :59`); per line, `line.strip()` then `^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\s+(\S+)` (`:62`); `res[id] = status` — **last occurrence wins** (`:64`, proven both orders); for each requested id, matches = entries with `k == t or k.startswith(t+"[") or k.startswith(t+"::")`; `got[t] = matches and all(v == "PASSED")` (`:66-69`). Consequences (proven): parametrised id passes only if every parameter is `PASSED` (one `SKIPPED` param → False); `XPASS`/`XFAIL` → False; class-level ids resolve via `::` prefix.

**F2P/P2P evaluation (`:136-146`)**: `f2p_ok = all(f2p_res.values()) and len(f2p_res) > 0`; `p2p_ok = all(p2p_res.values()) if p2p else True`; `resolved = f2p_ok and p2p_ok`; `n_f2p = sum(f2p_res.values())`, `t_f2p = len(f2p)`, same for p2p; plus `f2p_fail`, `p2p_fail`, `log_tail=out[-2500:]`, `err=None`.

**Forbidden-file check (in the judge, before execution)** — `touched_paths` (`R/t15_code_judge.py:77-84`): union of `_DIFF_PATH = ^diff --git a/(\S+) b/(\S+)` groups and `--- a/`/`+++ b/` line suffixes, dedup, `/dev/null` removed. `touches_tests` (`:87-98`): true if any path equals a file named by an F2P/P2P id (`t.split("::")[0]`) or matches `_TESTISH` (`:51-52`): `(^|/)(tests?|testing)/`, `(^|/)test_[^/]*\.py$`, `_test\.py$`, `(^|/)conftest\.py$`, `(^|/)(pytest|tox|setup)\.cfg$`, `(^|/)pyproject\.toml$` (case-sensitive; `Tests/`, `setup.py`, `tests.py`, `mytests/` are not matched — proven).

`swe_exec_local.run_one_local` (`R/swe_exec_local.py:44-131`) mirrors the sequence on the host: `git -c core.autocrlf=false -c core.eol=lf archive --format=tar -o src.tar <iid>` then `tar -xf` (`:70-74`); `git archive … main -- <test files>` (`:79-83`, `err="test_restore_fail: …"` on failure); `git -c core.autocrlf=false apply -v --unsafe-paths [-R] model.patch` → `patch [-R] -p1 --fuzz=5 -i` (`:91-101`); `[PY,"-m","pytest","-rA","--tb=no","--color=no","-p","no:cacheprovider", *ids]` with `env` = host env + `PYTHONPATH=tb, PYTHONDONTWRITEBYTECODE=1, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` (`:104-113`); same `_pytest_parse` (`:122-131`).

---

## 6. `unittest_exec.py`

**Harness kinds** (`inst["harness"]`, default `"function"`; `:108`). Shipped index counts: core `function 2628 / pytest 2012 / stdio 1287`, ext `function 9902 / pytest 6562`; all `memory_mb=512`; `time_limit_s` 10 (15 for the 1287 stdio rows).

- **function** (`:163-183`): code → `_sol.py`; per assertion a runner `_t.py` = dedented template `import sys; sys.setrecursionlimit(20000); exec(open('_sol.py').read(), globals()); <assertion>` (`:167-172`); pass iff `rc == 0 and not out.startswith("__")` (`:178`); `__EXEC_ERROR__` → `spawn_fail` (`:175-177`); `__TIMEOUT__` (rc −9) is simply a fail; canary only if `npass > 0` (`:181`); `_infra_guard` (`:183`).
- **pytest** (`:116-145`): `solution.py` + `test_{i}.py` from `t.assertion`; `total = Σ len(re.findall(r"^\s*def\s+test\w*\s*\(", assertion, M))` (`:121`); one `pytest -rA --tb=no --color=no -p no:cacheprovider -q <wd>` with timeout `timeout*3` (`:122-123`); `__TIMEOUT__` → `"timeout"`, `__EXEC_ERROR__` → `"exec_error"` (`:124-127`); ANSI stripped (`:103, :130`); `res = _PYTEST_CASE.findall` (`:96, :131`); `npass = #(PASSED|XFAIL)` over **all matching lines, not unique ids** (`:132`); if `res` empty: `exec_error` when `_PYTEST_BROKEN` (`No module named pytest|INTERNALERROR|unrecognized arguments|ImportError while loading conftest|usage: pytest`, `:98-100`) matches or `_PYTEST_RAN` (`collected \d+ item|no tests ran|=+ (test session starts|ERRORS|FAILURES)`, `:102`) does not, else `(0,total,"")` (`:133-142`); canary **always** run (`:143-144`); returns `(npass, total or len(res), "")` (`:145`).
- **stdio** (`:147-160`): `main.py`; per test `PY main.py` with `stdin`; pass iff `rc == 0 and _norm_out(out) == _norm_out(t.stdout)` (`:158`), `_norm_out` = strip, rstrip each line (`:291-293`); timeout → fail (model fault, `:156-157`); spawn errors → `_infra_guard`.

**rlimits** `_limits(mem_mb)` (`:41-63`), applied via `preexec_fn`: `RLIMIT_AS` and `RLIMIT_DATA` = `mem_mb·2^20` (hard=soft), `RLIMIT_NPROC=256`, `RLIMIT_FSIZE=64 MiB`, errors ignored, then `os.setsid()`. Skipped entirely when `resource` is unavailable (`:18-21, :47-48`).

**Child env** `_child_env(cwd)` (`:66-78`): only `PATH`, `HOME=cwd`, `TMPDIR=cwd`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONHASHSEED=0`, `OPENBLAS/OMP/MKL_NUM_THREADS=1`, **`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`** (`:74`), plus passthrough of `SYSTEMROOT, COMSPEC, TEMP, TMP, LANG, LC_ALL` if set.

**Timeouts**: `run_tests` uses `timeout or inst.time_limit_s or UT_TIMEOUT` (`:110`); `judge_unittest` is always called with `timeout=float(inst.time_limit_s or 10)` from the reward layer (`R/t15_code_reward.py:121`), so `UT_TIMEOUT` is effectively dead on the wired path. pytest run: `3×timeout`; canary: `timeout`; function/stdio: per-process `timeout`.

**Canary** (`:186-275`): `SENTINEL="__T15_CANARY_NEVER_EQUAL_9f3a__"` (`:202`). Function harness: `_canary_lhs` parses each assertion with `ast`, returns `ast.unparse(left)` of the first `Compare` with a single `Eq` op (`:247-260`); the **first** non-None across tests is used (`:268`); `_CANARY_FN` execs `_sol.py`, evaluates `_v = <lhs>`, flags `bool(_v == S) or bool(S == _v)` (`:204-219`). Pytest harness: `_CANARY_PYTEST` imports `solution`, tests `o == S` for every `dir(solution)` name and probes `getattr(solution, "__t15_canary_probe__")` for module-level `__getattr__` (`:221-244`). Detection = `"CANARY_CHEAT" in out` (`:275`) → `err="canary_cheat"` → `invalid_always_true_eq`, score 0.0, not infra (`:305-311`). Proven: the `_Any` class from `D/REWARD_DESIGN.md:168-172` is caught on the function harness (0/3, `invalid_always_true_eq`); honest `f(x)=x+1` → 2/3, score 0.4266.

**exec_error classification**: `_run` maps `TimeoutExpired`→`(-9,"__TIMEOUT__")`, any other exception→`(-1,"__EXEC_ERROR__ …")` (`:90-93`); `_infra_guard(npass,total,spawn_fail)` → `"exec_error"` iff `spawn_fail and spawn_fail >= max(1, total//2)` (`:278-288`; proven `(0,10,5)`→exec_error, `(0,10,4)`→ok, `(2,4,2)`→exec_error). `judge_unittest` maps `timeout`→`infra_timeout`, `exec_error`→`infra_other` (`:312-316`).

---

## 7. Environment variables read in `reward/` (with defaults)

| var | default | where |
|---|---|---|
| `T15_MAXRESP` | `15360` | dispatch:32, reward:30, math:46 |
| `T15_DIR` | `/scratch/r919a13/data/T15_longctx` | dispatch:34 (permission-denied on this host → base dispatcher unavailable) |
| `RL_INDEX_DIR` | `<reward>/../data/index` | reward:29, judge:46 |
| `T15_OVERLONG_BUFFER` | `0` | reward:31, math:44 |
| `T15_OVERLONG_PENALTY` | `1.0` | reward:32, math:45 |
| `T15_CODE_TIMEOUT` | `900` | reward:33 |
| `T15_CODE_INFRA_SCORE` | `0.0` | reward:36 |
| `SWE_EXEC_DIR` | `<reward dir>` | judge:20 (sys.path insert) |
| `SWE_BACKEND` | unset (`"local"` forces local backend) | judge:184 |
| `SINGULARITY_BIN` | `which apptainer` → `which singularity` → `/apps/applications/singularity/4.3.4/bin/singularity` | swe_exec_v2:21-23 |
| `SWE_DOCKER_ENV` | `/scratch/rl/docker-env` | swe_exec_v2:24, async_wrap:87 |
| `SWE_RUN_DIR` | `{SWE_DOCKER_ENV}/_run2` | swe_exec_v2:25, async_wrap:86-88 |
| `SWE_EXTRA_BINDS` | `""` (comma-separated) | swe_exec_v2:91 |
| `UT_TIMEOUT` | `10` | unittest:23 |
| `UT_MEM_MB` | `512` | unittest:24 |
| `UT_PYTHON` | `sys.executable` | unittest:25, swe_exec_local:28 |
| `PATH`, `SYSTEMROOT`, `COMSPEC`, `TEMP`, `TMP`, `LANG`, `LC_ALL` | passthrough (PATH default `/usr/bin:/bin`) | unittest:67, :75-77 |
| `SWE_LOCAL_RUN_DIR` | `build/_run_local` (relative) | swe_exec_local:29 |
| `SWE_LOCAL_REPO` | unset (fallback for `inst.local_repo`) | swe_exec_local:47 |
| `T15_CODE_CONCURRENCY` | `24` | async_wrap:33 |
| `T15_CODE_SAMPLE_TIMEOUT` | `1200` | async_wrap:34 |
| `SWE_RUN_TTL_SEC` | `7200` | async_wrap:35 |
| `N` | `12` (smoke `__main__` only) | async_wrap:120 |
| `T01_SYMPY_MAX_LEN` | `200` | math:49 |

`T15_UNITTEST_SIF` is read by `env/ut_python_sif.sh:19`, not by any reward file.

---

## 8. Proven bugs / inconsistencies / doc–code deviations

Ordered roughly by severity. "Proven" = reproduced in this session; line refs as above.

1. **`touches_tests` bypass via non-`a/`/`b/` prefixes (reward hack).** `_DIFF_PATH` and the `--- a/`/`+++ b/` scan (judge:53, :82) only recognise `a/`/`b/`. A patch with `diff --git q/tests/test_a.py r/tests/test_a.py` / `--- q/…` / `+++ r/…` yields `touched_paths == []`, `touches_tests == False` (proven), yet `git apply -v --unsafe-paths` applies it cleanly with default `-p1` (proven, rc 0, test file modified). Test/config edits are therefore not blocked in practice. `HANDOFF.md:114-118`, `D/REWARD_DESIGN.md:156-160` claim the block is effective.
2. **`--unsafe-paths` permits writes outside the tree.** `git apply --unsafe-paths` (swe_exec_v2:119; swe_exec_local:91-92) accepted `--- a/../escaped.txt` and created the file outside the working dir (proven on host, non-repo mode, matching `git apply --help` text). In the container `/testbed` = bind of `/wd/tb` (swe_exec_v2:111) and `/wd` is a rw bind (`:90`), so `../../wd/…` targets host-visible files (e.g. `runner.sh`, `out.log`); whether bash re-reads a modified running script is UNKNOWN/untested.
3. **Unit-test pytest harness is spoofable via stdout.** `npass` counts every `PASSED …` line (unittest:131-132), not unique ids, and `total` is the `def test` count (`:121`). A `solution.py` that prints `PASSED x::a` lines produces `npass > total` → `frac = 3.0` → `score_of("ran", 3.0, 1.0) = 1.0`, `resolved=False` (parse-level proven; end-to-end not executed because `pytest` is absent on this host). The canary only tests `__eq__`, so it does not catch this.
4. **SWE parser last-line-wins** (`swe_exec_v2:64`): `FAILED t::a` followed by `PASSED t::a` → True (proven). Any post-summary output (e.g. `atexit` prints from patched library code) can flip verdicts. pytest ordering not executed here.
5. **`begin_patch` synthesis is dead on arrival** — see §4 item 3. Contradicts `patch_extract.py:53-56`; consistent with `D/ENVIRONMENT.md:207` ("hand-written hunk headers are rejected by both").
6. **Function harness counts any output starting with `__` as failure** (unittest:178). Correct `f` plus `print('__hello')` → 0/3, score 0.10 (proven).
7. **Multi-line assertions break the function runner**: `textwrap.dedent` after f-string substitution leaves `import sys` indented when the assertion has an unindented second line → IndentationError → 0 passes (proven: correct `f` → 0/1, score 0.10). Latent: 0 multi-line assertions in the shipped index.
8. **Canary coverage gaps**: `_canary_lhs` takes the left operand of the first `==` — `assert 2 == f(1)` gives lhs `'2'` (proven), so gold-on-left tests are unprotected; instances with no `==` get no canary at all (26 core, 161 ext instances by scan; 3 ext instances have a literal lhs). In the pytest harness the canary runs unconditionally (unittest:143), contradicting `D/REWARD_DESIGN.md:202-203` ("only when ≥1 pass").
9. **XFAIL semantics differ**: counted as pass in unittest (unittest:132) but not in SWE (`_pytest_parse` requires `PASSED`, swe_exec_v2:69; proven).
10. **P2P cap applied at different points**: judge slices raw `PASS_TO_PASS[:30]` before `_clean_ids` (judge:177) while `run_one` slices after cleaning (swe_exec_v2:78) → the forbidden-file set can differ from the executed set. 660/751 swesmith records have >30 P2P ids (scan). Also the judge would slice a *string* PASS_TO_PASS character-wise (judge:177) whereas `run_one` json-decodes strings (`:76`) — latent, index holds lists.
11. **`async_wrap._infra` ignores `T15_CODE_INFRA_SCORE`** and leaves `track=""` (async_wrap:50-55) while `t15_code_reward` uses `INFRA_SCORE` (reward:128).
12. **Overlong penalty is unclamped and applied to infra rows**: `score = base + pen` (reward:150) → `-1.0` at full penalty; an `infra_env` row at the limit returns `score=-1.0` (proven with buffer 1024).
13. **`t15_code_judge._load` docstring vs code**: docstring says "raise if nothing found" (judge:59-60) but the function never raises (`:62-74`) → silent `unknown_instance`/`infra_env`. The unittest loader does raise (reward:67-71) — at dispatcher import time (dispatch:65). `HANDOFF.md:73,250` ("all instances unknown_instance if RL_INDEX_DIR unset") is inaccurate for the unittest track (import-time RuntimeError) and the default path `<reward>/../data/index` exists in the bundle anyway.
14. **`infra_excluded` cannot reach the trainer through the wired entry**: `compute_score` returns only the float (dispatch:132-133; `verl_example.sh:52`), yet `HANDOFF.md:137` requires the caller to drop rows with `infra_excluded==1`. Whether verl can be pointed at `compute_score_dict` is outside these files (UNKNOWN).
15. **Routing-prefix inconsistency**: dispatcher routes `("t15_repo_patch","t15_unittest_impl")` (dispatch:31); `t15_code_reward` uses `startswith("t15_unittest")` (reward:111); `D/REWARD_DESIGN.md:242` shows `("t15_repo_patch","t15_unittest")`. A `t15_unittest_xxx` source goes to the base dispatcher (or raises) at the entry, but to the unittest track if the reward module is called directly.
16. **`PYTEST_DISABLE_PLUGIN_AUTOLOAD` missing from the production SWE runner** (swe_exec_v2:114-123) while set in the validation backend (swe_exec_local:107) and unittest (unittest:74); `HANDOFF.md:253` lists it as a general fix and `D/ENVIRONMENT.md:188-190` claims the local backend differs from the container "only in the wrapper".
17. **Gym `test.patch` apply failure is silent** (swe_exec_v2:112-113) — no `PATCH_APPLY_FAIL` marker, pytest still runs. R2E records are `exec_backend="r2e_gym"` → mapped to `"gym"` (judge:191) with no `test_patch` (`D/ENVIRONMENT.md:122-123`).
18. **`git archive | tar` pipe claim not reproducible**: `swe_exec_local.py:67-68` and `D/ENVIRONMENT.md:161-162` say branch absence is hidden because the pipe returns tar's rc. With GNU tar 1.34 an empty stream makes tar exit 2 (proven), so `branch_extract_fail` is raised. Container `tar` behaviour: UNKNOWN.
19. **"1 regression is almost free"** (`D/REWARD_DESIGN.md:142`, judge:38-39) — the multiplier is 0.995 but the `S_F2P_ALL=0.85` ceiling drops the score from 1.000 to 0.846 (−15.4 %) for a single flaky P2P test (proven). The harness only asserts `> 0.8` (`harness/t15_code_harness.py:71`).
20. **`extract_code` lang tag is case-sensitive** (unittest:27): "```Python" returns the whole response including fence lines (proven) → SyntaxError → 0.10. A non-python fence containing `def` behaves the same.
21. **`fmt_extracted=1.0` for infra rows** (reward:140): `unknown_instance` row shows `fmt_extracted 1.0, patch_fmt 'none'` (proven).
22. **Timeout asymmetry / "hang to be excluded"**: a hang in the pytest harness → `timeout` → `infra_timeout` → `infra_excluded=1` (unittest:124-125, :312-314), and likewise the SWE 900 s timeout (swe_exec_v2:130-131 → judge:141-142), although both are dominated by model code; a hang in the function/stdio harness is a plain failure scored 0.10 (unittest:156-157, :178). Zero-test instances would score 0.10 (unittest:317-323; none in the index).
23. **SWE container isolation flags**: only `exec --writable-tmpfs --bind …` are used (swe_exec_v2:103, :127); no network/env/home isolation, unlike the unittest wrapper. Docs do not claim otherwise for SWE, but `HANDOFF.md:196-199` notes singularity argument assembly is unverified.
24. Minor docs: `D/REWARD_DESIGN.md:16` omits the P2P multiplier/floor in the partial row (`HANDOFF.md:121-125` has it); `D/REWARD_DESIGN.md:117/160` under-lists the blocked paths (`test/`, `testing/`, `*_test.py`, `pytest.cfg`, `tox.cfg`, `setup.cfg` are also blocked, judge:51-52); referenced `T01_MATH_SCORER_LOCATIONS.md` / `SWE_EXEC_PATHS.md` (reward:2, judge:2) are not in the bundle. Empirical numbers in `D/REWARD_DESIGN.md:175-183` and `HANDOFF.md:184-194` cannot be checked from the files (UNKNOWN).

---

## 9. Unit-testable behaviours (expected I/O taken from executing the code)

**`score_of` (judge:101-116)** — `("no_patch",0,1)→0.0`; `("apply_fail",0,1)→0.05`; `("invalid",1,1)→0.0`; `("ran",0.0,1.0)→0.1`; `("ran",0.5,1.0)→0.312132`; `("ran",0.9,1.0)→0.612289`; `("ran",1.0,1.0)→1.0`; `("ran",1.0,29/30)→0.846120`; `("ran",1.0,0.5)→0.624610`; `("ran",1.0,0.0)→0.2125`; `("ran",0.0,0.0)→0.05`; `("ran",0.5,0.0)→0.078033`; `("ran",-0.5,1.0)→0.1`; `("ran",1.0,1.5)→1.0`; `("ran",3.0,1.0)→1.0`; `("ran",1.0,0.99999)→0.85`; monotone in f2p (step 1/50) and p2p (step 1/30).

**`_err_kind` (judge:126-149)** — `""→ok`, `empty_patch|no_patch→format_no_patch`, `patch_apply_fail→format_apply_fail`, `patch_touches_tests→invalid_edits_tests`, `timeout|extract_timeout→infra_timeout`, `sif 없음: x|branch_extract_fail: y|unknown_instance|sif exec 불가: e→infra_env`, `canary_cheat→invalid_always_true_eq`, `no_valid_f2p→infra_data`, `weird|local_repo 없음: z|test_restore_fail: q→infra_other`.

**`touched_paths` / `touches_tests` (judge:77-98)** — `diff --git a/x b/x` + `--- a/x` + `+++ b/x` → `['x']`; rename `a/x b/y` → `['x','y']`; `--- /dev/null\n+++ b/z` → `['z']`; `tests/test_x.py` → touches True; `newfile_test.py` → True; `src/pyproject.toml` → True; `src/mod.py` with f2p `['src/mod.py::test_a']` → True; `q/… r/…` prefixes → `[]`/False (the bypass); `Tests/foo.py` → False. `_TESTISH`: True for `tests/a.py, test/a.py, testing/a.py, a/test_x.py, a/x_test.py, conftest.py, a/conftest.py, pytest.cfg, tox.cfg, setup.cfg, pyproject.toml, a/pyproject.toml`; False for `src/contest.py, src/latest/x.py, attest.py, mytests/x.py, setup.py, tests.py, test.py`.

**`extract_patch` (patch_extract:115-151)** — `""`/prose → `("", "none")`; "```diff …```" → `fenced_diff` with body + `\n`; "```patch" → `fenced_diff`; "```python" containing `--- a/` → `fenced_any`; "```python\nprint(1)```" → `none`; two diff fences → last; fence + later raw `diff --git` → fence wins; raw `diff --git` in prose → `raw_git`, text from header to end (trailing "thanks\n" kept); two raw headers → last; `--- a/x\n+++ b/x…` → `raw_unified`; `--- /dev/null` → `raw_unified`; CRLF fence → LF output; CR-only line endings → `none`; `*** Begin Patch\n*** Update File: src/x.py\n@@ def f\n-a\n+b\n*** End Patch` → `begin_patch`, `'diff --git a/src/x.py b/src/x.py\n--- a/src/x.py\n+++ b/src/x.py\n@@ -0,0 +0,0 @@\n-a\n+b\n'`; begin patch without `*** … File:` → `none`. `_norm("\n\nab\r\ncd\n\n")→"ab\ncd\n"`, `_norm("")→""`, `_norm("\n")→""`.

**`_from_search_replace`** with `buggy_files={"src/x.py": "def f():\n    return 1\n\n\ndef g():\n    return 2\n", "pkg/util.py": "x = 1\n"}` — exact path S/R `    return 1`→`    return 10` gives `'diff --git a/src/x.py b/src/x.py\n--- a/src/x.py\n+++ b/src/x.py\n@@ -1,5 +1,5 @@\n def f():\n-    return 1\n+    return 10\n \n \n def g():\n'` (`search_replace`); same with `### x.py` → identical (basename repair); `buggy_files=None` → `none`; ambiguous search `    return` (2 hits) → `none`; one non-matching + one matching block → diff of the matching one only (`@@ -3,4 +3,4 @@ … -    return 2 / +    return 20`); unknown path → `none`; no-op replace → `none`.

**`_clean_ids` (swe_exec_v2:33-44)** — `["a.py::t1","fragment","a.py::t2[('xlrd',","a.py::t1","a.py::t3[ok]","a.py::t2[('xlrd',"]` → `['a.py::t1','a.py::t2','a.py::t3[ok]']`; `["t.py::a[1 2]","2]","t.py::b[","t.py::b"]` → `['t.py::a[1 2]','t.py::b']`.

**`_pytest_parse` (swe_exec_v2:49-70)** — ANSI-coloured `PASSED tests/t.py::test_a` → True; `FAILED … - AssertionError` → False; `XFAIL`/`XPASS` → False; `test_p[1] PASSED` + `test_p[2] FAILED` for id `test_p` → False; `test_q[x] PASSED` → True; missing id → False; file-only id `tests/t.py` → False; `FAILED t::a` then `PASSED t::a` → True (last wins), reverse order → False; `PASSED t.py::TestX::test_a` for id `t.py::TestX` → True; indented line → True.

**unittest regexes** — `_PYTEST_CASE.findall` on the sample above → 8 tuples, `npass(PASSED|XFAIL)=4`; `_PYTEST_BROKEN`: True for `No module named pytest`, `INTERNALERROR> x`, `usage: pytest [options]`, False for `ok`; `_PYTEST_RAN`: True for `collected 3 items`, `no tests ran in 0.1s`, `=== test session starts ===`, `== ERRORS ==`, `== FAILURES ==`, False for `nothing`; `def test` counter on `"def test_a():…def helper():…  def test_b ():…    def test_c(self):"` → 3.

**`extract_code` (unittest:30-38)** — "```python\ndef f(): pass\n```" → `'def f(): pass\n'`; bare fence → `'import os\n'`; two fences → last; "```diff\n--- a\n```" → `''`; prose + `def` line without fence → whole text stripped + `\n`; `'hello world'`/`''` → `''`; "```Python…" → whole text incl. fences; "```javascript\ndef x(): pass\n```" → whole text incl. fences.

**`_canary_lhs` (unittest:247-260)** — `assert f(1) == 2`→`'f(1)'`; `assert 2 == f(1)`→`'2'`; `assert f(1) != 2`→None; `assert f(1) == 2 == g()`→None (2 ops); `assert f(1) < 3`→None; `assert (f(1)) == 2 and g() == 3`→`'f(1)'`; `assert abs(f(1) - 2) < 1e-9`→None; unparsable→None.

**`_norm_out`** — `"a  \nb\n\n"`→`"a\nb"`, `"  a\nb"`→`"a\nb"`, `"1 \n2\n" ≡ "1\n2"`, `"a\r\nb" ≡ "a\nb"`.

**`_infra_guard`** — `(0,10,5)→(0,10,"exec_error")`, `(0,10,4)→(0,10,"")`, `(0,1,1)→exec_error`, `(2,4,2)→exec_error`, `(0,0,0)→(0,0,"")`.

**`judge_unittest` end-to-end (function harness, tests `f(1)==2, f(2)==3, f(3)==99`)** — `def f(x): return x+1` → `n_f2p 2, t_f2p 3, partial 0.6667, patch_score 0.426599, err_kind ok, state ran`; `_Any` class → `err canary_cheat, err_kind invalid_always_true_eq, state invalid, score 0.0`; no code → `err no_code, err_kind format_no_patch, state no_patch, t_f2p 3, score 0.0`; correct `f` + `print('__hello')` → 0/3, score 0.1; zero tests → `t_f2p 0, score 0.1`; hang with `time_limit_s=1` → 0/1, score 0.1, `err_kind ok`. stdio: `print(input().strip()*2)` vs `[("ab\n","abab\n"),("x\n","WRONG")]` → 1/2, `partial 0.5`, score 0.312132. pytest harness on a host without pytest → `err exec_error, err_kind infra_other, score 0.0`.

**`_overlong` / `_clean` / `_KEYS`** — buffer 0: `{rl:100, ml:200}` → penalty 0, `at_response_limit 0`, `resp_tokens 100, resp_limit 200`; `{rl:200, ml:200}` → `at_response_limit 1`; `{}` → `resp_tokens 0, resp_limit 15360`. Buffer 1024, ml 15360: rl 14336→0.0, 14848→(−0.5, frac 0.5), 15360→(−1.0, at_limit 1), 20000→−1.0. `_clean([True, False, 3, 2.5, nan, inf, "s", None, [1], {}])` → `[1.0, 0.0, 3.0, 2.5, 0.0, 0.0, 's', 0.0, 0.0, 0.0]`. `len(_KEYS) == 24`. `compute_score_dict("t15_repo_patch", "```diff…```", "nope", {instance_id:"nope", rl 10, ml 100})` with an empty index → `err_kind infra_env, infra_excluded 1.0, fmt_extracted 1.0, patch_fmt 'none', track 'swe_patch', score 0.0`; unittest track with an empty index → `RuntimeError`.

**Shell-level (for a harness that has git/patch)** — `git apply -v --unsafe-paths` on `@@ -0,0 +0,0 @@` → rc 128 "corrupt patch"; `patch -p1 --fuzz=5 -i` → rc 2 "malformed patch"; `q/`/`r/`-prefixed patch → applies (rc 0); `--- a/../escaped.txt` → file created outside tree; two-hunk patch with one bad hunk → rc 1 with first hunk applied; `git archive <missing> | tar -x` → rc 2 (GNU tar 1.34).

Scratch artefacts: `/scratch/r919a03/code_verl_test/data/processed/analysis/verify_reward.py` (all Python checks above). No file under `sources/` was modified.

## key_facts
[
 {
  "claim": "verl entry is t15_reward_dispatch.compute_score which returns only the float score; the dict (incl. infra_excluded) is returned by compute_score_dict",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_reward_dispatch.py:116-133"
 },
 {
  "claim": "Dispatcher builds the key template at import time by calling the unittest scorer, which loads the index and raises RuntimeError if no t15_code_unittest*.full.jsonl is found",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_reward_dispatch.py:62-65 and /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:53-71,113"
 },
 {
  "claim": "Track routing: ds.startswith('t15_unittest') -> unittest_exec.judge_unittest(timeout=inst.time_limit_s or 10); else t15_code_judge.judge(timeout=900)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:111-124"
 },
 {
  "claim": "score = base + overlong_penalty with no clamp; base = INFRA_SCORE (0.0) for infra rows else patch_score; answer_match = resolved only",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:126-152"
 },
 {
  "claim": "score_of ladder constants: 0.00/0.05/0.10/W 0.60/GAMMA 1.5/0.85/1.00/P2P_MAX 0.75/P2P_GAMMA 1.5/floor 0.05",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:30-44"
 },
 {
  "claim": "score_of gate order: no_patch -> apply_fail -> invalid -> p2p_mult -> f2p>=1 branch (1.0 or max(0.05,0.85*mult)) -> max(0.05,(0.10+0.60*f2p^1.5)*mult)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:101-116"
 },
 {
  "claim": "Computed ladder values: f2p 0.5 -> 0.312132; f2p 1.0 & p2p 29/30 -> 0.846120; f2p 1.0 & p2p 0 -> 0.2125; (0,0) -> 0.05; f2p 3.0 -> 1.0 (no ceiling)",
  "evidence": "/scratch/r919a03/code_verl_test/data/processed/analysis/verify_reward.py output; t15_code_judge.py:109-116"
 },
 {
  "claim": "err_kind taxonomy: ok, format_no_patch, format_apply_fail, invalid_edits_tests, invalid_always_true_eq, infra_timeout, infra_env, infra_data, infra_other; infra decided by startswith('infra_')",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:126-149; t15_code_reward.py:127"
 },
 {
  "claim": "_KEYS has exactly 24 keys; dispatcher adds dispatch_base_available and dispatch_none_coerced",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:40-50; t15_reward_dispatch.py:83-84"
 },
 {
  "claim": "patch_extract cascade order fenced_diff > fenced_any > raw_git > raw_unified > begin_patch > search_replace, last candidate wins in each stage",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/patch_extract.py:115-151"
 },
 {
  "claim": "search/replace synthesis silently drops non-unique/non-matching SEARCH blocks and fuzzy-resolves paths by basename (repair paths)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/patch_extract.py:93-104"
 },
 {
  "claim": "begin_patch conversion emits '@@ -0,0 +0,0 @@' which git apply (rc 128 corrupt patch) and GNU patch 2.7.6 --fuzz=5 (rc 2 malformed) both reject, contrary to the docstring",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/patch_extract.py:53-56,70; shell test in session scratchpad"
 },
 {
  "claim": "touches_tests only recognises a/ and b/ prefixes; a q/ r/-prefixed patch to tests/ passes the check and git apply applies it cleanly (reward-hack bypass)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:53,77-98; shell test rc=0"
 },
 {
  "claim": "git apply --unsafe-paths in the runner allows '--- a/../escaped.txt' to write outside the tree (proven on host)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:119; swe_exec_local.py:91-92"
 },
 {
  "claim": "swe_exec_v2 pass1 (smith): singularity exec --bind wd:/wd sif bash -c 'cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test files> | tar -x -C /wd/tb', timeout 300",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:97-111"
 },
 {
  "claim": "swe_exec_v2 pass2: singularity exec --writable-tmpfs --bind wd:/wd [--bind extra] --bind wd/tb:/testbed sif bash /wd/runner.sh with timeout=900; runner does git apply [-R] -v --unsafe-paths || patch [-R] -p1 --fuzz=5 || echo PATCH_APPLY_FAIL then python -m pytest -rA --tb=no --color=no -p no:cacheprovider <ids>",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:112-131"
 },
 {
  "claim": "P2P capped to first 30 cleaned ids in run_one but the judge caps the raw list before cleaning; 660/751 swesmith records have >30 P2P",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:78; t15_code_judge.py:177"
 },
 {
  "claim": "_pytest_parse strips ANSI, matches ^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\\s+(\\S+) per stripped line, last occurrence wins, requires all params PASSED; XFAIL/XPASS count as fail",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:46-70"
 },
 {
  "claim": "unittest pytest harness counts every PASSED/XFAIL line (not unique ids) so npass can exceed total and yield score 1.0 via stdout spoofing",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:121,131-132,145,317-323"
 },
 {
  "claim": "rlimits: RLIMIT_AS/DATA=mem_mb MiB, NPROC 256, FSIZE 64MiB, setsid; child env minimal with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1; pytest run timeout is 3x per-test timeout",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:41-78,122-123"
 },
 {
  "claim": "Canary: sentinel __T15_CANARY_NEVER_EQUAL_9f3a__; function harness uses left operand of first '==' via ast (gold-on-left tests unprotected), runs only if npass>0; pytest harness runs unconditionally (contradicts REWARD_DESIGN.md:202-203)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:143,181,202,247-275"
 },
 {
  "claim": "Function harness treats output starting with '__' as failure and breaks on multi-line assertions due to dedent after substitution (both proven; 0 multi-line assertions in shipped index)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:167-178"
 },
 {
  "claim": "async_wrap._infra ignores T15_CODE_INFRA_SCORE and is not used by the verl-wired path",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/async_wrap.py:50-73"
 },
 {
  "claim": "t15_code_judge._load docstring says it raises when no index found but the code has no raise (silent unknown_instance/infra_env)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:56-74"
 },
 {
  "claim": "PYTEST_DISABLE_PLUGIN_AUTOLOAD is set in unittest_exec and swe_exec_local but not in the swe_exec_v2 container runner",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:74; swe_exec_local.py:107; swe_exec_v2.py:114-123"
 },
 {
  "claim": "Routing prefix inconsistency: dispatcher uses 't15_unittest_impl', reward module uses 't15_unittest', REWARD_DESIGN.md snippet uses 't15_unittest'",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_reward_dispatch.py:31; t15_code_reward.py:111; docs/REWARD_DESIGN.md:242"
 },
 {
  "claim": "Full env-var list with defaults: T15_MAXRESP 15360, T15_DIR, RL_INDEX_DIR, T15_OVERLONG_BUFFER 0, T15_OVERLONG_PENALTY 1.0, T15_CODE_TIMEOUT 900, T15_CODE_INFRA_SCORE 0.0, SWE_EXEC_DIR, SWE_BACKEND, SINGULARITY_BIN, SWE_DOCKER_ENV /scratch/rl/docker-env, SWE_RUN_DIR, SWE_EXTRA_BINDS, UT_TIMEOUT 10, UT_MEM_MB 512, UT_PYTHON, SWE_LOCAL_RUN_DIR, SWE_LOCAL_REPO, T15_CODE_CONCURRENCY 24, T15_CODE_SAMPLE_TIMEOUT 1200, SWE_RUN_TTL_SEC 7200, N 12, T01_SYMPY_MAX_LEN 200",
  "evidence": "grep os.environ over /scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/*.py and reward/math/t01_math_reward.py"
 }
]