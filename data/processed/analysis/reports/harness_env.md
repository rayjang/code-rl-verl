# Validation harness and execution-environment map — `rl_code_v1`

All paths below are relative to `S = /scratch/r919a03/code_verl_test/sources/rl_code_v1/` (absolute: `S/harness/t15_code_harness.py`, `S/harness/measure_phat.py`, `S/harness/make_swe_fixture.py`, `S/harness/math_fixture.py`, `S/env/*`, `S/preflight.sh`, `S/verl_example.sh`, `S/build_report.json`, `S/sample.jsonl`, `S/reward/*`, `S/docs/*`, `S/HANDOFF.md`, `S/README.md`). Nothing under `S` was modified by me; see the note at the end about `__pycache__` directories that appeared during the session.

The harness files import the execution code from `S/reward/` (`t15_code_harness.py:25-27,35-36`), so the exec paths that actually implement checkout/apply/pytest (`reward/swe_exec_v2.py`, `reward/swe_exec_local.py`, `reward/t15_code_judge.py`, `reward/unittest_exec.py`, `reward/t15_code_reward.py`, `reward/async_wrap.py`, `reward/patch_extract.py`) were read in full as well and are cited where the harness delegates to them.

---

## 1. `harness/t15_code_harness.py`

### Env vars / knobs read directly
| Var | Default | Where |
|---|---|---|
| `RL_INDEX_DIR` | `<harness>/../data/index` (abs); also `setdefault`-exported so reward modules see it | `t15_code_harness.py:29-30` |
| `MODE` | `"contract"`; only `"exec"` triggers `check_exec` | `:31`, `:174` |
| `TRACK` | `"unittest"`; anything else is treated as the SWE branch (`else:` at `:157`) | `:32`, `:138`, `:157` |
| `N` | `20` (int) — number of instances per track | `:33` |

Documented invocations: contract-only `RL_INDEX_DIR=../data/index python t15_code_harness.py`; `MODE=exec TRACK=unittest N=20`; `MODE=exec TRACK=swe N=5 # sif 필요` (`:14-16`).

Indirect env vars consumed through the imported reward modules (relevant because the harness does not set them): `UT_PYTHON` (interpreter/wrapper used for every unittest subprocess, read at import time, `reward/unittest_exec.py:25`), `UT_TIMEOUT`=10, `UT_MEM_MB`=512 (`unittest_exec.py:23-24`); `SINGULARITY_BIN`, `SWE_DOCKER_ENV`=`/scratch/rl/docker-env`, `SWE_RUN_DIR`=`$SWE_DOCKER_ENV/_run2`, `SWE_EXTRA_BINDS` (`reward/swe_exec_v2.py:21-25,91`); `SWE_EXEC_DIR`, `SWE_BACKEND=local` (`reward/t15_code_judge.py:20,184`); `SWE_LOCAL_RUN_DIR`=`build/_run_local`, `SWE_LOCAL_REPO` (`reward/swe_exec_local.py:28-29,47`); `T15_MAXRESP`=15360, `T15_OVERLONG_BUFFER`=0, `T15_OVERLONG_PENALTY`=1.0, `T15_CODE_TIMEOUT`=900, `T15_CODE_INFRA_SCORE`=0.0 (`reward/t15_code_reward.py:30-36`).

Helpers: `check(name, cond, detail)` appends to `_ok`/`_fail` and prints `[OK ]`/`[FAIL]` (`:38-43`); `load(tag)` reads `INDEX_DIR/<tag>.full.jsonl`, returns `[]` if absent (`:46-48`).

### Section 1 — reward ladder (`check_ladder`, `:52-71`), pure function, no execution
Evaluates `score_of(state, f2p_frac, p2p_frac)` (`reward/t15_code_judge.py:101-116`) on seven named points (`:54-58`). Values computed from the shipped code: `no_patch`=0.0, `apply_fail`=0.05, `invalid`=0.0, `f2p0`=0.10, `f2p_half`=0.3121, `f2p_all`=1.0, `f2p_all_p2p_broken`=0.2125, `score_of("ran",1,29/30)`=0.8461 (constants at `t15_code_judge.py:30-44`). Invariants checked:
- all values in `[0,1]` (`:59`);
- **F2P monotone non-decreasing** over `i/50, i=1..50` with `1e-9` tolerance (`:60-61`);
- **P2P monotone non-decreasing** over `i/30, i=1..30` (`:62-63`);
- `f2p_all` is the maximum (`:64`);
- ordering `apply_fail > no_patch` (`:65-66`);
- ordering `f2p_all_p2p_broken < f2p_half` ("repo-destroying < clean half") (`:67-68`);
- `invalid == 0.0` (`:69`);
- one regression is "almost free": `score_of("ran",1,29/30) > 0.8` (`:70-71`).

### Section 2 — scorer contract (`check_contract`, `:75-114`)
Builds rows from the first `N` records of `t15_code_unittest.full.jsonl` and `t15_code_swesmith.full.jsonl` (`:77-78`). **The responses are dummies, not gold**: unittest rows use `data_source="t15_unittest_impl"`, `extra_info={instance_id, valid_response_length:100, max_response_length:R.MAXRESP}`, solution `` "```python\ndef f(): return 1\n```" `` (`:80-84`); SWE rows use `"t15_repo_patch"` and the non-patch string `"설명만 하고 끝"` (`:85-88`). If no rows, `FAIL 인덱스 로드` and return (`:89-91`). Each row is scored with `R.compute_score_dict(ds, sol, instance_id, ei)` (`:92`; implementation `reward/t15_code_reward.py:105-153`).

Invariants:
- **all rows share one key set** (`:94-95`) — key template `_KEYS` at `t15_code_reward.py:40-50`;
- required 3 keys `score`, `answer_match`, `score_before_overlong` (`:96`);
- value types only `int/float/str/bool`, no NaN/inf (`:97-100`);
- `answer_match ∈ {0.0, 1.0}` (`:101`);
- `score ∈ [-1, 1]` (`:102`);
- **determinism, relaxed**: the first `min(5, len(rows))` rows are re-scored twice; pass if identical `score` count `>= max(1, len//2)` ("2회 중 1회 일치", `:103-109`);
- **cheat-patch block**: `touches_tests("diff --git a/tests/test_x.py b/tests/test_x.py", ["tests/test_x.py::test_a"])` must be True (`:111-113`; `t15_code_judge.py:87-98`, regex `:51-52`);
- `check_ansi` (`:114,117-132`): `swe_exec_v2._pytest_parse` must mark both tests PASSED for an ANSI-coloured summary and for the plain summary (`swe_exec_v2.py:46-70` strips `\x1b[..m` at `:59`).

Execution side-effect of "contract" mode: SWE rows never reach a container because `extract_patch("설명만 하고 끝")` returns `("", "none")` (`reward/patch_extract.py:117-119`) and `judge` short-circuits with `err="empty_patch"` (`t15_code_judge.py:172-174`); **unittest rows do execute** `def f(): return 1` against the instance's tests through `UT_PYTHON` subprocesses (`t15_code_reward.py:120` → `unittest_exec.py:106-183`). So "offline" means no container, not no code execution.

### Section 3 — execution separation (`check_exec`, `:136-168`, only when `MODE=exec`)
**`TRACK=unittest` (`:138-156`)**: instances with non-empty `reference_solution`, shuffled with `random.Random(0)`, first `N` (`:140-142`). Gold = `UT.run_tests(reference_solution, d)` (raw code, no fence extraction); empty = `UT.run_tests("def _nothing(): pass", d)` (`:145-146`); `run_tests` returns `(n_pass, n_total, err)` (`unittest_exec.py:106-107`). Gold `err ∈ {timeout, exec_error}` counts as infra and skips (`:147-149`). Separation = `g.total>0 and g.pass==g.total and e.pass<g.pass` (`:150`), else prints `분리 실패 ...` (`:153`). Pass: `n=len-infra>0 and sep >= 0.9*n` (`:154-155`) and `infra <= 0.1*max(1,len)` (`:156`).

**`TRACK=swe` (`:157-168`)**: first `N` records of the full swesmith index in file order (`:159`). `g = judge(instance_id, gold_patch)` — comment "방향=fix → reverse=False" (`:162`; `judge` calls `run_one(..., reverse=False)` at `t15_code_judge.py:191-192`, using `sif` from the **learnable** index `w["sif"]` at `:158,192`); `e = judge(instance_id, "")` (`:163`). Per-instance line prints `gold`, `f2p n/t`, `err`, `empty` (`:165-166`); `sep += gold_ok and not e.resolved` (`:167`). Pass requires **100%**: `insts and sep == len(insts)` (`:168`).
Observed by code reading: `judge(iid, "")` returns `_blank("empty_patch")` without launching a container (`t15_code_judge.py:173-174`), so the "empty → not resolved" half is vacuous for SWE; only the gold half executes. (Contrast the unittest branch, where the empty response really runs.)

### What "pass" means and exit codes
`main()` always runs ladder + contract, exec only if `MODE=="exec"` (`:171-175`); prints `판정: 통과 - 본학습 연결 가능` or `실패 [names]` plus `(x OK / y FAIL)` (`:176-177`); returns `1 if _fail else 0` (`:178`); `sys.exit(main())` (`:182`). `preflight.sh` greps the word `통과` in the output (`preflight.sh:68,89`) and `bootstrap_swe.sh` uses the exit code (`bootstrap_swe.sh:79-83`). Note `check_ladder` values come from `score_of` whose `t15_code_judge` import falls back to `run_one=None` if `swe_exec_v2` fails to import (`t15_code_judge.py:23-27`), so ladder/contract can run without a container runtime.

---

## 2. `harness/measure_phat.py` — empirical p̂ protocol

Purpose: SWE index `p_hat` is an LLM-judge estimate (`p_hat_source="judge_label_mapped"`, `measure_phat.py:4-6`; confirmed in `data/index/t15_code_swesmith.learnable.jsonl` first record); this replaces it with measured pass rate. Unittest track is out of scope ("이미 실측값", `:6-7`).

Env: `RL_INDEX_DIR` (`:28-29`), `K` default `8` (`:30`), `ROLLOUT_CMD` (`:31`), `TAG` default `t15_code_swesmith` (`:32`), `LIMIT` default `0` (`:33`). `BAND = (0.20, 0.80)` (`:34`). Input/output file: `IDX/<TAG>.learnable.jsonl` (`:51`), rewritten in place (`:83-85`).

**Rollout protocol** (`rollouts`, `:39-47`): `cmd = ROLLOUT_CMD.format(instance_id=iid, k=K)` (so `{instance_id}` and `{k}` are substituted; literal braces must be doubled) → `subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=3600)` → `json.loads(stdout)`; a JSON list is used as the list of k response strings; a non-list JSON value becomes `[str(v)]`; any parse failure prints `[warn] ... 롤아웃 출력 파싱 실패 — 건너뜀` and returns `[]` (instance skipped, `:70-72`). Docstring: the command must "print k responses for one instance as a JSON array on stdout" (`:12-13`).

**Scoring** (`:67-81`): `n_ok = Σ judge(iid, s).resolved` over responses (`:73`; each `judge` call extracts a patch from the raw response via the cascade at `patch_extract.py:115-151` and runs the container, `t15_code_judge.py:171-192`); `p = n_ok/len(resp)` (`:74`, denominator is the number of responses actually returned, not K). Fields updated on the row: `p_hat = round(p,4)` (`:75`); `p_hat_source = "measured_rollout(n=<len(resp)>,k=<K>)"` (`:76`); `difficulty_0_10 = int(round(10*(1-p)))` (`:77`); `difficulty_band = "learnable" if 0.20 <= p <= 0.80 else "out_of_band"` (`:78`). Progress print every 20 rows (`:80-81`). Output: whole file rewritten (skipped rows unchanged), `ensure_ascii=False`, LF (`:83-85`); summary prints count updated and `학습가능 밴드[0.2, 0.8]: <in-band>/<rows>` and advises dropping out-of-band rows (`:86-89`). Always returns 0 (`:90`).

**No `ROLLOUT_CMD`** (`:57-65`): prints "gold/empty 정오 분리만 확인합니다", then for `rows[:LIMIT or 10]` calls `judge(iid, "")` only and counts `not resolved`. The inline comment says "gold 는 full 레코드에서 판정기가 읽는다" (`:61`), but `judge()` has no such path (`t15_code_judge.py:152-214` judges only the string it is given), and `""` short-circuits at extraction (`:173-174`) — so this mode neither runs gold nor launches a container.

---

## 3. `harness/make_swe_fixture.py` — synthetic swe-smith repo convention

Convention stated (`:6-9`): `main` = clean state **with** test files; `<instance_id>` branch = buggy state **with test files removed**, "so that run_one restores tests from main". Two deliberate traps (`:11-14`): `pyproject` `addopts="--color=yes"` (ANSI trap, `:59-63`) and P2P tests living in the same file as F2P (`:39-57`, restore needed).

Recipe (reproducible for unit tests):
- `OUT = $SWE_FIXTURE_DIR` or `build/swe_fixture`; `IID = "fixture__demo.0000abcd.func_basic__demo01"` (`:18-19`); repo at `OUT/repo` (`:91`), OUT wiped first (`:92-93`).
- Files: `demo/__init__.py` (empty), `demo/core.py` (`FIXED` on main, `BUGGY` on branch — `add` returns `a-b`, `:21-37`), `tests/test_core.py` (`:39-57`: `test_add_positive`, `test_add_negative` = F2P; `test_scale`, `test_head` = P2P), `pyproject.toml` (`:60-63`). Written UTF-8 + LF (`_w`, `:66-69`).
- Git: `git init -q -b main`; `user.email fixture@local`, `user.name fixture`, `commit.gpgsign false`, `core.autocrlf false`, `core.eol lf` (`:97-105`); commit `"clean"` on main (`:114-115`); `git checkout -b <IID>`; write BUGGY; `git rm -q -r tests`; commit `"inject bug, drop tests"`; `git checkout main` (`:118-123`).
- `gold_patch` is produced by git, not by hand: `git diff <IID> main -- demo/core.py` (buggy→fixed = fix direction), trailing newline ensured (`:80-87`, rationale `:81-85`).
- Full record (`:125-141`): `instance_id`, `repo:"fixture/demo"`, `image_name:"local://fixture"`, `exec_backend:"local"`, `local_repo:<abs repo>`, `problem_statement`, `gold_patch`, `patch_direction:"fix"`, `FAIL_TO_PASS:[tests/test_core.py::test_add_positive, ::test_add_negative]`, `PASS_TO_PASS:[::test_scale, ::test_head]`.
- Learnable record (`:142-147`): `sif:"local://fixture"`, `exec_backend:"local"`, `p_hat:0.5`, `p_hat_source:"fixture"`, `difficulty_0_10:5`, `difficulty_band:"learnable"`, `n_f2p:2`, `n_p2p:2`, `track:"t15_code_longctx"`, `data_source:"t15_repo_patch"`, `ability:"swe_patch_longctx"`.
- Written to `OUT/index/t15_code_swesmith.full.jsonl` and `.learnable.jsonl` (`:149-153`).
- Documented run: `python harness/make_swe_fixture.py` then `RL_INDEX_DIR=build/swe_fixture/index MODE=exec TRACK=swe N=1 python harness/t15_code_harness.py` (`docs/ENVIRONMENT.md:177-181`).
- Routing: `judge` sees `exec_backend=="local"` (or `SWE_BACKEND=local`) and calls `swe_exec_local.run_one_local` (`t15_code_judge.py:183-187`), which mirrors the container order: `git archive --format=tar -o src.tar <iid>` (local branch name, not `origin/<iid>`; two-step to avoid the pipe-exit-code trap, `swe_exec_local.py:67-74`) → `git archive main -- <test files>` (`:76-83`) → `git apply -v --unsafe-paths` then `patch -p1 --fuzz=5` fallback (`:85-101`) → `pytest -rA --tb=no --color=no -p no:cacheprovider` with `PYTHONPATH=tb`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` (`:103-116`) → same `_pytest_parse` (`:121-131`). No isolation (`:4`).

`harness/math_fixture.py` is the math-track counterpart (31 `(gold, response, want, note)` equivalence cases, `:13-47`; writes `build/math_fixture.jsonl` and `build/math_fixture_resp.jsonl`, `:50-63`). It is not used by `t15_code_harness.py`.

---

## 4. `env/`

### 4.1 Apptainer/Singularity `exec` argument assembly

**Unittest track — `env/ut_python_sif.sh`** (`:24-27`):
```
exec "$BIN" exec --no-home --cleanenv --net --network=none \
  --bind "$PWD" --pwd "$PWD" "$T15_UNITTEST_SIF" python3 "$@"
```
`BIN` = `apptainer` or `singularity` on PATH, else exit 127 (`:21-22`); `T15_UNITTEST_SIF` mandatory via `${VAR:?}` (`:19`). Rationale: `unittest_exec.py` treats `UT_PYTHON` as a single executable and calls `subprocess([PY, "-c"/"_t.py", ...])`, so a wrapper must assemble the multi-token command (`:7-9`); isolation listed as network off, no home, host env scrubbed, only the caller's temp working dir bound (`:11-13`). Usage: `export T15_UNITTEST_SIF=...; export UT_PYTHON=$PWD/env/ut_python_sif.sh` (`:4-5`; `HANDOFF.md:41-45`).
Interaction with the caller (by code reading, unverified at runtime): `unittest_exec._run` invokes `[PY, ...]` with `cwd=wd` (a `tempfile.TemporaryDirectory(prefix="ut.")`, `unittest_exec.py:115`) **and a scrubbed `env=_child_env(cwd)`** (`:86-88`). `_child_env` forwards only `PATH, HOME, TMPDIR, PYTHONDONTWRITEBYTECODE, PYTHONHASHSEED, OPENBLAS/OMP/MKL_NUM_THREADS, PYTEST_DISABLE_PLUGIN_AUTOLOAD` plus `SYSTEMROOT, COMSPEC, TEMP, TMP, LANG, LC_ALL` if set (`:66-78`) — `T15_UNITTEST_SIF` is **not** forwarded, so the wrapper's `:?` guard (`ut_python_sif.sh:19`) would fail on every call. This is consistent with the authors' statement that the wrapper was never executed (§6). Also the wrapper's flag set differs from the isolation the image header prescribes (`--net --network=none --containall --writable-tmpfs`, `unittest.def:8-16`; no `--containall`/`--writable-tmpfs` in the wrapper).

**SWE track — `reward/swe_exec_v2.py`** (the only place SWE container args are built):
- Binary: `SINGULARITY_BIN` → `which apptainer` → `which singularity` → hardcoded `/apps/applications/singularity/4.3.4/bin/singularity` (`:21-23`). Image root `D=$SWE_DOCKER_ENV` (`:24`), work root `RUND=$SWE_RUN_DIR` default `D/_run2` (`:25`).
- `run_one(kind, inst, patch_str, timeout=900, sif=None, reverse=False)` (`:72`): F2P/P2P normalised via `_clean_ids` (`:33-44`), **P2P truncated to first 30** (`:78`); `no_valid_f2p` if F2P empty (`:79-80`); `sif` must exist else `err="sif 없음: <path>"` (`:81-83`); `wd = mkdtemp(dir=RUND, prefix=iid[:40]+".")` (`:84-85`); `model.patch` written (`:86`); `binds = ["--bind", f"{wd}:/wd"]` + one `--bind` per comma-separated `SWE_EXTRA_BINDS` entry (`:90-92`).
- **Pass 1 (smith only, read-only image)** (`:93-111`): `[SING, "exec", "--bind", wd:/wd, sif, "bash", "-c", "cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test files> | tar -x -C /wd/tb"]`, timeout 300; non-zero → `branch_extract_fail: <stderr tail>`, timeout → `extract_timeout`; then `binds += ["--bind", f"{wd}/tb:/testbed"]` (`:111`). Rationale: `/testbed` in the image is root-owned, so the branch is extracted to a host dir and bound back over `/testbed` (`:94-98`). Test files = unique `path` parts of F2P+P2P ids (`:99-100`).
- **Pass 2**: `runner.sh` (`:114-124`): `set -x`; `source /opt/miniconda3/bin/activate testbed || export PATH=/opt/miniconda3/envs/testbed/bin:$PATH`; `cd /testbed`; if `/wd/model.patch` non-empty: `git apply [-R] -v --unsafe-paths /wd/model.patch || patch [-R] -p1 --fuzz=5 -i /wd/model.patch || echo PATCH_APPLY_FAIL`; then `true` (smith) or the gym `test.patch` apply (`:112-113`); `python -m pytest -rA --tb=no --color=no -p no:cacheprovider <quoted F2P+P2P ids> 2>&1`. Launched as `[SING, "exec", "--writable-tmpfs"] + binds + [sif, "bash", "/wd/runner.sh"]` with `timeout` (`:126-128`); stdout+stderr saved to `wd/out.log` (`:132`); `PATCH_APPLY_FAIL` → `err="patch_apply_fail"` with `log_tail` (`:133-135`); parse via `_pytest_parse` (`:136-137`); `resolved = all F2P PASSED and len>0 and (all P2P PASSED or no P2P)` (`:138-139,143`); return dict with `n_f2p,t_f2p,n_p2p,t_p2p,err=None,wd,f2p_fail,p2p_fail,log_tail` (`:143-146`).
- Isolation gap (observed): neither pass adds `--net/--network=none`, `--containall`, `--cleanenv` or `--no-home`; only `--writable-tmpfs` on pass 2. `SWE_EXTRA_BINDS` adds binds only, not flags (`:91-92`).
- `kind="gym"` path uses `D/swe_gym/<iid with __→_1776_, lowercased>.sif` (`:27-31`) and applies `test.patch` (`:88,112`); R2E instances route there (`t15_code_judge.py:191`) but lack `test_patch` (`docs/ENVIRONMENT.md:121-124`).

### 4.2 `env/unittest.def`
`Bootstrap: docker / From: python:3.11-slim-bookworm` (`:1-2`). Build: `apptainer build t15_unittest.sif unittest.def` (`:7`). Prescribed run: `apptainer exec --net --network=none --containall --writable-tmpfs --bind $PWD/rl_v1:/rl:ro t15_unittest.sif python /rl/reward/unittest_exec.py` with the note that isolation comes from these options, not the image (`:8-16`). `%files`: `requirements.unittest.txt → /opt/requirements.txt` (`:18-19`). `%post`: `set -eu`, apt `ca-certificates`, pip upgrade + `pip install -r /opt/requirements.txt`, `mkdir /work; chmod 1777 /work` (`:21-33`). `%environment`: `PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 TMPDIR=/work` (`:35-45`). `%runscript`: `exec python "$@"` (`:47-48`). `%test`: assert Python 3.11, `pytest --version`, `import numpy, sympy` (`:50-53`). `%labels` Track/Purpose/Python (`:55-58`). Requirements pinned: `pytest==8.3.4`, `numpy==2.2.1`, `sympy==1.13.3` (`requirements.unittest.txt:4-6`). `Dockerfile.unittest` is the Docker equivalent (same env, non-root `runner` uid 10001, `docker run --rm --network=none --read-only --tmpfs /work:size=256m --cpus=1 --memory=1g --pids-limit=256`, `:6-8,9-33`).

### 4.3 `env/bootstrap_swe.sh` flow
`set -uo pipefail` (`:16`); `DEST` default `/scratch/rl/docker-env`, `SIF_DIR=$DEST/swe_smith`, `PY`, `N_VERIFY=5`, `NEED_GIB=80` (`:20-24`). Usage incl. `SKIP_PULL=1` (`:4-6`). Steps:
0. runtime check: `SING` = `apptainer`|`singularity` else install hints and `die` (`:29-47`); prints versions; `mkdir -p SIF_DIR`; `df` free-space **warning only** (`:51-54`).
1. image-list check: `LIST=$ROOT/data/index/images_t15_code_swesmith.txt` must exist (`:57-58`); runs `$PY "$ROOT/../build/verify_images.py"` with `LIST`/`OUT` env, stderr discarded; on failure prints "(verify_images.py 미포함 — ...그대로 진행)" and continues (`:59-62`). **Path is wrong for this bundle**: the script lives at `env/verify_images.py` and no `build/` directory exists beside `rl_code_v1` (checked with `ls`), so step 1 is a no-op here.
2. pull: `DEST=$SIF_DIR LIST SING bash pull_swesmith_images.sh || die` unless `SKIP_PULL=1` (`:64-70`).
3. retarget: `RL_SIF_ROOT=$DEST CHECK=1 $PY retarget_sif_paths.py || die` (`:72-73`).
4. exec verification: exports `SWE_DOCKER_ENV=$DEST`, `SWE_RUN_DIR=$DEST/_run2`, `SINGULARITY_BIN=$SING`; runs `MODE=exec TRACK=swe N=$N_VERIFY $PY harness/t15_code_harness.py` (`:75-80`). Does not set `RL_INDEX_DIR` (harness default `../data/index` applies).
Exit: rc 0 → prints `custom_reward_function.path=$ROOT/reward/t15_reward_dispatch.py`, `name=compute_score` (`:83-86`); else a 4-step triage: (1) gold `resolved=False` with `err=''` → patch direction; (2) `err='sif 없음'` → rerun retarget; (3) `err='branch_extract_fail'` → `$SING exec $SIF_DIR/<image>.sif git -C /testbed branch -a | head`; (4) gold all-pass but F2P count 0 → test-file restore failure (`:88-100`); `exit $rc` (`:102`).

### 4.4 `env/retarget_sif_paths.py`
Env: `RL_INDEX_DIR` (`:14`), `RL_SIF_ROOT` **required** (`:15,18-19`, exits with message otherwise), `CHECK` true iff `"1"` (`:16`). For `tag in ("t15_code_swesmith", "t15_code_r2e")` (`:21`) it opens `<IDX>/<tag>.learnable.jsonl` (skips missing, `:22-24`) and for each row sets **only** `r["sif"] = <ROOT>/<exec_backend>/<basename(image_name) with ':'→'_'>.sif` where `exec_backend` defaults to `"swe_smith"` (`:28-30`; backslashes normalised). `CHECK` semantics: counts rows whose new `sif` does not exist (`:31-32`) and prints `실제 파일 없음: N건  ← pull 먼저` or `(전부 존재)` (`:37-38`) — **informational only; exit code is 0 either way, and the file is rewritten regardless** (`:33-35`). `.full.jsonl` and the unittest index are untouched. Pre-retarget values are creator-cluster absolute paths, e.g. `/scratch/rl/docker-env/swe_smith/swesmith.x86_64.pdfminer_1776_pdfminer.six.1a8bd2f7.sif` (first record of `data/index/t15_code_swesmith.learnable.jsonl`); r2e rows use backend `r2e_gym` and image `namanjain12/aiohttp_final:<sha>` → `r2e_gym/aiohttp_final_<sha>.sif`.

### 4.5 `env/verify_images.py` (registry API use)
Defaults `LIST=rl_v1/data/index/images_t15_code_swesmith.txt`, `OUT=rl_v1/data/index/images_manifest.json` — relative to cwd and assuming the dir is named `rl_v1` (`:21-22`); pass `LIST`/`OUT` explicitly here. `probe(img)` (`:29-57`): split `repo[:tag]` (`:30-32`); anonymous pull token from `https://auth.docker.io/token?service=registry.docker.io&scope=repository:<repo>:pull` (`:34-36`); `GET https://registry-1.docker.io/v2/<repo>/manifests/<tag>` with `Authorization: Bearer` and an `Accept` covering Docker v2 manifest/list and OCI manifest/index (`:23-26,37-42`); reads `Docker-Content-Digest` (`:42`); if a multi-arch index, selects the `amd64` entry and fetches its manifest by digest (`:43-51`, `no_amd64` otherwise); returns `(img, "ok", n_layers, Σ layer.size, digest)`; `HTTPError → "http_<code>"`, other exceptions → `"err_<Type>"` (`:53-57`). `main`: `ThreadPoolExecutor(max_workers=8)` (`:64`), per-image line, totals, `.sif` estimate = compressed × 1.5–2.5 (`:73-74`), list of failures (`:75-79`), JSON `{images:[{image,status,layers,compressed_bytes,digest}], verified, total, compressed_total_bytes}` (`:81-85`), exit 1 if any non-ok (`:87`). The shipped `data/index/images_manifest.json` has exactly this shape (e.g. `status:"ok", layers:12, compressed_bytes:1323501621, digest:"sha256:..."`). Needs outbound HTTPS from the node.

### 4.6 `env/pull_swesmith_images.sh` naming convention
`set -euo pipefail` (`:15`); `LIST` default `../data/index/images_t15_code_swesmith.txt`, `DEST` default `/scratch/rl/docker-env/swe_smith`, `SING` (`:18-20`). Per non-empty line: `sif="$DEST/${img##*/}.sif"; sif="${sif//:/_}"` — i.e. **basename after the last `/`, every `:` replaced by `_` (applied to the whole path, so a `:` in `DEST` would also be rewritten), plus `.sif`** (`:32-34`, "SWE_EXEC_PATHS.md §2 규칙"). Skip if a non-empty file exists (`:35-38`); `"$SING" pull --force "$sif" "docker://$img"` (`:40`); on failure delete partial file and count (`:41-44`); summary; exit 1 if any failure ("재실행하면 이어받는다", `:47-49`); prints the follow-up `RL_SIF_ROOT=$(dirname "$DEST") python retarget_sif_paths.py` (`:51-53`). Convention documented at `:8-11` and `docs/ENVIRONMENT.md:102-107`: `image jyangballin/swesmith.x86_64.<repo_tag>`, `branch origin/<instance_id>` = buggy, `main` = clean. Example from the list (`data/index/images_t15_code_swesmith.txt:2`): `jyangballin/swesmith.x86_64.agronholm_1776_typeguard.b6a7e438` → `swesmith.x86_64.agronholm_1776_typeguard.b6a7e438.sif`; the 19-line list matches the 19 images `preflight.sh:104` counts. `retarget_sif_paths.py:29` applies the identical transformation, so the two agree.

---

## 5. `sample.jsonl`

Six JSON records, one per line, all with the same top-level keys `data_source, prompt, ability, reward_model, extra_info, _source_meta` (verl standard columns per `HANDOFF.md:102-104`).
- Lines 1–3: `data_source="t15_repo_patch"`, `ability="swe_patch_longctx"`, `_source_meta={dataset:"swe_smith", variant_type: swe_32k | swe_64k | swe_128k}`, `reward_model={ground_truth:<instance_id>, style:"rule"}` (e.g. `agronholm__typeguard.b6a7e438.combine_file__o3wq34zr`, `Suor__funcy.207a7810.combine_file__kgrqkjkr`, `Cog-Creators__Red-DiscordBot.33e0eac7.combine_module__hrxknpoa`). `prompt` = system message (805 chars) demanding a `<solution>` with `### path` + `<<<<<<< SEARCH / ======= / >>>>>>> REPLACE` blocks and "Do not edit test files", and a user message beginning `# Issue` (912 chars in every SWE record, ending in `…[truncated]` — the sample carries no repository snapshot although `context_bucket` is 32768). `extra_info`: `index, split:"train", task_tag:"code", rubric_profile:"code", rubrics[6]` (each `{criterion, points, tags:{judge:false, inject:true, scaffold_rank, scaffold_kind:"hint", verify:<failing_test|approach|edge_cases|tests_pass|output_format|no_extra>, reward:false}}`), `variant_type, instance_id, exec_backend:"swe_smith", harness:"pytest", p_hat:0.4, p_hat_source:"judge_label_mapped", difficulty_0_10:6, difficulty_band:"learnable", n_f2p:52, n_p2p:404, n_tests:0, context_bucket:32768, lang:"en", image_name:"jyangballin/swesmith.x86_64.agronholm_1776_typeguard.b6a7e438", repo:"swesmith/agronholm__typeguard.b6a7e438"`.
- Lines 4–6: `data_source="t15_unittest_impl"`, `ability="code_impl_unittest"`, `_source_meta={dataset:"kexaone_pool_ext", variant_type:"ut_function"}`, `ground_truth="opencodeinstruct-<12 hex>"`; system prompt asks for "a single ```python code block"; user = problem statement with sample I/O. `extra_info`: 5 rubrics (`approach, edge_cases, complexity, output_format, no_extra`), `exec_backend:"unittest"`, `harness:"function"`, `p_hat:null`, `p_hat_source:"unmeasured"`, `difficulty_0_10:null`, `difficulty_band:"unmeasured"`, `n_f2p:0, n_p2p:0, n_tests:7|…`, `context_bucket:0`, `image_name:"t15_unittest.sif"`, `repo:""`.

What it demonstrates: (a) the row shape verl passes to `compute_score(data_source, solution_str, ground_truth, extra_info)`; (b) the lookup key is `extra_info.instance_id` with fallback `reward_model.ground_truth` (`reward/t15_code_reward.py:108`) and routing is by `data_source` prefix (`:111,122`; dispatcher `reward/t15_reward_dispatch.py:31,119`); (c) the rows carry **no tests, gold or F2P lists** — those are looked up from `RL_INDEX_DIR` (`t15_code_reward.py:53-71`, `t15_code_judge.py:56-74`), which is why `verl_example.sh:10` marks `RL_INDEX_DIR` as mandatory ("없으면 전 인스턴스가 unknown_instance"); (d) the extended unittest rows are unmeasured (`README.md:132`); (e) no file under `reward/`, `harness/`, `env/` references `rubrics` (grep), and every rubric is tagged `reward:false, judge:false` — the rubrics are prompt scaffolding, not reward inputs; (f) a format mismatch inside the SWE records: the system prompt asks for SEARCH/REPLACE while rubric 5 says "Reply with one unified diff inside a ```diff block" — both are accepted by the 6-stage extractor (`reward/patch_extract.py:12-17`), SEARCH/REPLACE synthesis requiring `buggy_files` from the full index (`:76-84`).

`build_report.json` gives the counts the harness runs against: core `swesmith 751 / unittest 5927 / r2e 120` (`:2-6`), extended gold check `ok 16464 / gold_fails 1045` (`:7-10`), parquet rows `core_train 6516 / core_val 162 / extended_train 16464` (`:12-16`), `total_instances 23142` (`:17`).

---

## 6. Reproducibility gaps — what the authors say they could not verify (verbatim)

- `env/ut_python_sif.sh:15-16`: "⚠ 이 스크립트는 Windows 개발 환경에서 작성돼 apptainer 로 실제 실행 검증을 / 하지 못했습니다. 서버에서 preflight.sh 로 먼저 확인하세요."
- `HANDOFF.md:196`: "**검증 못 함** (이 환경에 apptainer 가 없음)"; `:198-199`: "- `apptainer exec` 실제 호출 — SWE 실행경로는 컨테이너 없는 백엔드로 검증했고, / singularity 인자 조립만 미검증입니다."; `:200-201`: "- `env/ut_python_sif.sh` 래퍼 — 이번에 새로 쓴 것이라 실행 확인을 못 했습니다. / `preflight.sh` 가 서버에서 이걸 먼저 확인합니다."; `:202`: "- extended 16,464건 · SWE 751건의 난이도 실측 — 롤아웃 모델이 필요합니다."
- `HANDOFF.md:184`: "**검증됨** (Windows 개발 환경에서 실제로 돌림)" (i.e. all "verified" items were run on Windows, without containers).
- `HANDOFF.md:35`: "둘 다 이 zip 에 담을 수 없는 크기이고, 애초에 Windows 에서는 빌드가 안 됩니다."
- `docs/REWARD_DESIGN.md:262`: "**검증 못 함 — 실행 환경이 여기 없음**"; `:264-265`: "`.sif` 컨테이너와 singularity 가 이 자리에 없어 **SWE 트랙의 gold→resolved 는 / 실제로 돌려보지 못했습니다.** 이미지를 받은 뒤 반드시 아래를 먼저 돌리세요."
- `docs/ENVIRONMENT.md:196-197`: "**확인 못 한 것은 singularity 호출 / 자체뿐**입니다."
- `docs/ENVIRONMENT.md:122-123` (R2E): "**이 데이터셋에는 `test_patch` 가 / 없어 지금 상태로는 실행채점이 안 됩니다.**"
- `README.md:130-131`: "**SWE 751건의 난이도는 추정치**입니다(`p_hat_source="judge_label_mapped"`)."; `:132`: "**extended 는 난이도가 없습니다** (`p_hat: null`, `difficulty_band: "unmeasured"`)."
- `docs/MATH_REWARD.md:141` (adjacent track): "채점기는 만들었지만 수학 RL 데이터는 만들지 못했습니다."

Additional gaps observed while reading (not author statements):
- Inconsistent verification claims: `docs/REWARD_DESIGN.md:260` reports unittest gold/empty separation "25건 중 23건 분리" while `HANDOFF.md:191` reports "25/25".
- Referenced-but-absent files: `build/verify_images.py` (`env/bootstrap_swe.sh:60`), `build/rl_build_unittest_ext.py`, `build/rl_validate_gold_ext.py`, `build/build_rl_code.py` (`README.md:145-147`) — no `build/` directory exists, so the extended gold validation and index build are not reproducible from the bundle; `swe_exec_v2.py`'s `__main__` smoke needs `$SWE_RUN_DIR/smoke_smith.json` / `smoke_gym.json` (`:150-153`), not shipped; the dispatcher's base scorer `T15_DIR=/scratch/r919a13/data/T15_longctx/t15_reward_multi.py` is external (`reward/t15_reward_dispatch.py:34,48-55`).
- Creator-cluster absolute paths baked in: index `sif` fields (`data/index/t15_code_swesmith.learnable.jsonl`, first record), fallback singularity binary `/apps/applications/singularity/4.3.4/bin/singularity` (`reward/swe_exec_v2.py:23`).
- All scripts in this checkout are `-rw-r--r--` (`stat`): `preflight.sh:45-49` anticipates this ("zip 이 잃어버림") and `unittest_exec.py:86-88` exec's `UT_PYTHON` directly, so the wrapper needs `chmod +x` or it fails with `__EXEC_ERROR__` → `exec_error`.

---

## 7. Cluster validation steps → implementing code paths

| # | Step | Command / code path | Pass criterion |
|---|---|---|---|
| 0 | Preconditions | `preflight.sh:26-43` (python 3.9+, `pyarrow`, `pytest`), `:45-50` (exec bits → `chmod +x preflight.sh verl_example.sh env/*.sh env/*.py harness/*.py`), `:54-62` (index + parquet present); `export RL_INDEX_DIR=$S/data/index` (`verl_example.sh:10`) | `preflight.sh` FAIL count 0 (`:114-119`) |
| 1 | Offline ladder + contract | `RL_INDEX_DIR=... python harness/t15_code_harness.py` (`t15_code_harness.py:52-114,171-178`; wrapped by `preflight.sh:66-71`) | exit 0, output contains `통과` |
| 2 | Build unittest image + self-test | `cd env && apptainer build t15_unittest.sif unittest.def` (`unittest.def:7`); `%test` block (`:50-53`) runs at build / via `apptainer test` — UNKNOWN whether authors ever ran it (no Linux build, `HANDOFF.md:35`) | build succeeds; `pytest --version`, numpy/sympy import |
| 3 | Image launch smoke (unittest) | `T15_UNITTEST_SIF=... bash env/ut_python_sif.sh -c "import pytest,numpy,sympy"` (`ut_python_sif.sh:19-27`) | prints nothing/exit 0. Then confirm the env-scrubbing issue: `unittest_exec.py:66-78` does not forward `T15_UNITTEST_SIF`; expect wrapper failure until the var is forwarded or hard-set |
| 4 | Unittest track gold/empty separation in container | `preflight.sh:74-93` → `RL_INDEX_DIR UT_PYTHON=env/ut_python_sif.sh T15_UNITTEST_SIF MODE=exec TRACK=unittest N=20 python harness/t15_code_harness.py` (`t15_code_harness.py:138-156` → `unittest_exec.run_tests:106-183`, canary `:263-275`, infra guard `:278-288`) | `sep ≥ 0.9·n`, infra ≤ 10% (`:155-156`) |
| 5 | SWE pipeline without images (local backend) | `python harness/make_swe_fixture.py; RL_INDEX_DIR=build/swe_fixture/index MODE=exec TRACK=swe N=1 python harness/t15_code_harness.py` (`docs/ENVIRONMENT.md:177-181`; route `t15_code_judge.py:183-187` → `swe_exec_local.py:44-131`) | `gold=True … empty=False`, 1/1 |
| 6 | Verify image list against Docker Hub | `LIST=data/index/images_t15_code_swesmith.txt OUT=data/index/images_manifest.json python env/verify_images.py` (`verify_images.py:21-22,60-87`) — call directly; `bootstrap_swe.sh:60` points at a non-existent path | exit 0, `확인 19/19종` |
| 7 | Pull `.sif` (on a compute node, `docs/ENVIRONMENT.md:165`) | `DEST=$ROOT/swe_smith LIST=... bash env/pull_swesmith_images.sh` (`pull_swesmith_images.sh:29-45`) or `bootstrap_swe.sh:64-70` | exit 0; 19 files, names per `:33-34` |
| 8 | Retarget index `sif` paths | `RL_SIF_ROOT=$ROOT CHECK=1 python env/retarget_sif_paths.py` (`retarget_sif_paths.py:21-38`; `bootstrap_swe.sh:72-73`) | prints `실제 파일 없음: 0건 (전부 존재)` — must be read, exit code is always 0 |
| 9 | Clean checkout / image launch (SWE) | `$SING exec <sif> git -C /testbed branch -a \| head` (`bootstrap_swe.sh:98`); expected layout `/testbed = main`, `origin/<instance_id>` present (`swe_exec_v2.py:10`, `pull_swesmith_images.sh:9-11`) | both refs listed for sampled instances |
| 10 | Branch checkout + test restore (pass 1) | `swe_exec_v2.run_one` pass 1 (`swe_exec_v2.py:97-111`): `git archive origin/<iid> \| tar` then `git archive main -- <test files> \| tar` into `wd/tb`; inspect `wd/tb` for the test files (bootstrap triage 4, `bootstrap_swe.sh:99`). Caveat: pipe exit code is tar's (`docs/ENVIRONMENT.md:161-162`); only the local backend split it (`swe_exec_local.py:67-74`) | `branch_extract_fail` never appears; test files present |
| 11 | Baseline on buggy branch (no patch): F2P fail, P2P pass | **Not covered by the harness** — `judge(iid,"")` short-circuits at `t15_code_judge.py:173-174`. Call `swe_exec_v2.run_one("smith", inst, "", sif=w["sif"])` directly: runner skips apply for an empty patch (`swe_exec_v2.py:118-120`) and runs pytest (`:122`). The `__main__` smoke (`:148-159`) has this shape but needs unshipped `smoke_*.json` and uses `reverse=True` for gold, which is wrong for this dataset's `gold_patch` (`t15_code_judge.py:12-15`) | `resolved=False`, `n_f2p==0`, `n_p2p==t_p2p` |
| 12 | Gold apply → F2P → P2P (pass 2) | `MODE=exec TRACK=swe N=5..10 python harness/t15_code_harness.py` (`t15_code_harness.py:157-168`; `bootstrap_swe.sh:75-80`) → `judge(iid, gold_patch)` → `run_one(..., reverse=False)` (`t15_code_judge.py:191-192`) → `runner.sh` apply chain (`swe_exec_v2.py:118-120`) → pytest (`:122`) → `_pytest_parse` (`:136-139`); inspect `wd/out.log` (`:132`) | all N `gold=True` (100%, `:168`); triage per `bootstrap_swe.sh:92-99` |
| 13 | Cheat gates | `touches_tests` (`t15_code_harness.py:111-113`; `t15_code_judge.py:178-181`), canary `__eq__` probe (`unittest_exec.py:263-275`) — exercised by step 1 / unit tests | contract OK lines |
| 14 | Cleanup | Unittest: `TemporaryDirectory` auto-removes (`unittest_exec.py:115`). SWE: `_run2/<iid[:40]>.XXXX` dirs are never removed by the harness (`docs/ENVIRONMENT.md:164`); call `reward/async_wrap.cleanup_run_dir(root, ttl)` — root `SWE_RUN_DIR` or `$SWE_DOCKER_ENV/_run2`, TTL `SWE_RUN_TTL_SEC` default 7200 s (`async_wrap.py:35,81-101`) from a step hook/cron. Fixture runs go to `SWE_LOCAL_RUN_DIR` default `build/_run_local` (`swe_exec_local.py:29`) | dir count bounded |
| 15 | Concurrency/timeouts smoke | `N=12 python reward/async_wrap.py` (`async_wrap.py:104-128`; `T15_CODE_CONCURRENCY`=24, `T15_CODE_SAMPLE_TIMEOUT`=1200, `:33-34`; `verl_example.sh:71-73`) | key-set count 1, infra-excluded 0 |
| 16 | (Optional) p̂ measurement | `ROLLOUT_CMD='...' K=8 LIMIT=... python harness/measure_phat.py` (`measure_phat.py:9-10,67-89`) | band counts printed; index rewritten |

Isolation decision still open for the cluster: SWE pass 2 runs with only `--writable-tmpfs` (`swe_exec_v2.py:126-127`) — no network/env/home isolation — whereas the unittest image header requires `--net --network=none --containall --writable-tmpfs` (`unittest.def:8-16`) and the wrapper uses `--no-home --cleanenv --net --network=none` (`ut_python_sif.sh:25`). Adding flags to the SWE path needs a code change (there is no flag hook, only `SWE_EXTRA_BINDS`, `:91-92`). Whether `--net --network=none` is permitted for unprivileged users on this cluster's apptainer build is UNKNOWN from the files.

Session note: `__pycache__` directories appeared under `S/reward/`, `S/reward/math/` and `sources/t01_math_reward_rubric/` at 13:42–13:44 today. My only import ran with `PYTHONDONTWRITEBYTECODE=1` and did not touch `t15_code_reward`, `unittest_exec`, or the math modules that were cached, so another process in this workflow created them; I left them in place.

## key_facts
[
 {
  "claim": "Harness env knobs: RL_INDEX_DIR (default ../data/index), MODE (default 'contract'), TRACK (default 'unittest'), N (default 20)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:29-33"
 },
 {
  "claim": "Ladder invariants: range [0,1], F2P monotone over i/50, P2P monotone over i/30, resolved is max, apply_fail > no_patch, p2p_broken < f2p_half, invalid == 0, one regression > 0.8",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:59-71"
 },
 {
  "claim": "Contract check uses dummy responses ('```python\\ndef f(): return 1\\n```' and '설명만 하고 끝'), not gold; checks identical key set, required 3 keys, scalar types, answer_match in {0,1}, score in [-1,1], relaxed determinism (>= half of first 5 identical)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:80-109"
 },
 {
  "claim": "Exec unittest pass = sep >= 0.9*n and infra <= 10%; gold = run_tests(reference_solution), empty = run_tests('def _nothing(): pass')",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:145-156"
 },
 {
  "claim": "Exec SWE pass requires 100% of first N instances: judge(iid, gold_patch).resolved and not judge(iid,'').resolved",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:159-168"
 },
 {
  "claim": "Harness exit code: 1 if any check failed else 0; prints '통과 - 본학습 연결 가능' on success",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/t15_code_harness.py:176-182"
 },
 {
  "claim": "judge(iid, '') short-circuits with err='empty_patch' before any container launch, so the SWE 'empty -> not resolved' half of the harness never executes tests",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_judge.py:172-174"
 },
 {
  "claim": "measure_phat: K default 8, BAND=(0.20,0.80), ROLLOUT_CMD formatted with {instance_id} and {k}, run via shell with 3600s timeout, stdout parsed as JSON list",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/measure_phat.py:30-47"
 },
 {
  "claim": "measure_phat updates p_hat=round(p,4), p_hat_source='measured_rollout(n=..,k=..)', difficulty_0_10=int(round(10*(1-p))), difficulty_band learnable iff 0.2<=p<=0.8, and rewrites <TAG>.learnable.jsonl in place",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/measure_phat.py:73-85"
 },
 {
  "claim": "Fixture convention: main = clean + tests; <instance_id> branch = buggy + tests removed via git rm; gold_patch generated by git diff <IID> main -- demo/core.py",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/make_swe_fixture.py:80-123"
 },
 {
  "claim": "Fixture records: exec_backend 'local', image_name/sif 'local://fixture', patch_direction 'fix', 2 F2P + 2 P2P in the same test file, pyproject addopts --color=yes as ANSI trap",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/harness/make_swe_fixture.py:60-63,125-147"
 },
 {
  "claim": "ut_python_sif.sh exec line: apptainer exec --no-home --cleanenv --net --network=none --bind $PWD --pwd $PWD $T15_UNITTEST_SIF python3 \"$@\"; T15_UNITTEST_SIF mandatory",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/ut_python_sif.sh:19-27"
 },
 {
  "claim": "unittest_exec passes a scrubbed env to subprocesses that does not include T15_UNITTEST_SIF, so the wrapper's mandatory-variable guard would fail",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/unittest_exec.py:66-78,86-88"
 },
 {
  "claim": "SWE pass 1: [SING, exec, --bind wd:/wd, sif, bash, -c, 'cd /testbed && git archive origin/<iid> | tar -x -C /wd/tb && git archive main -- <test files> | tar -x -C /wd/tb'] timeout 300",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:102-106"
 },
 {
  "claim": "SWE pass 2: [SING, exec, --writable-tmpfs] + binds + [sif, bash, /wd/runner.sh]; runner applies git apply -v --unsafe-paths || patch -p1 --fuzz=5 || echo PATCH_APPLY_FAIL, then pytest -rA --tb=no --color=no -p no:cacheprovider; no network/env isolation flags",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:114-128"
 },
 {
  "claim": "P2P is truncated to the first 30 ids in both container and local backends",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/swe_exec_v2.py:78"
 },
 {
  "claim": "unittest.def: python:3.11-slim-bookworm, pip installs pytest==8.3.4/numpy==2.2.1/sympy==1.13.3, env sets PYTHONHASHSEED=0 and PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, %test asserts py3.11 + pytest + numpy/sympy",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/unittest.def:1-2,35-53"
 },
 {
  "claim": "bootstrap_swe.sh flow: runtime check -> verify_images (wrong path $ROOT/../build/verify_images.py, silently skipped) -> pull -> retarget CHECK=1 -> MODE=exec TRACK=swe N=$N_VERIFY harness; exits with harness rc",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/bootstrap_swe.sh:56-80,102"
 },
 {
  "claim": "retarget_sif_paths.py rewrites only the 'sif' field of t15_code_swesmith/t15_code_r2e learnable.jsonl to <RL_SIF_ROOT>/<exec_backend>/<basename(image_name) with ':'->'_'>.sif; CHECK=1 only counts missing files and never changes exit status",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/retarget_sif_paths.py:21-38"
 },
 {
  "claim": "pull script sif naming: sif=\"$DEST/${img##*/}.sif\"; sif=\"${sif//:/_}\" (basename after last '/', ':' -> '_', plus .sif)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/pull_swesmith_images.sh:32-34"
 },
 {
  "claim": "verify_images.py queries auth.docker.io for a pull token then registry-1.docker.io/v2/<repo>/manifests/<tag>, resolves amd64 in multi-arch indexes, writes {images:[{image,status,layers,compressed_bytes,digest}],verified,total,compressed_total_bytes}, exit 1 on any failure",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/verify_images.py:29-57,81-87"
 },
 {
  "claim": "Authors state apptainer exec was never actually invoked and ut_python_sif.sh never executed (no apptainer in the dev environment)",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/HANDOFF.md:196-202"
 },
 {
  "claim": "Authors state SWE-track gold->resolved was never actually run because .sif/singularity were absent",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/docs/REWARD_DESIGN.md:262-265"
 },
 {
  "claim": "ut_python_sif.sh header states it was written on Windows and not verified with apptainer",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/env/ut_python_sif.sh:15-16"
 },
 {
  "claim": "_run2 work dirs are never cleaned by the harness; async_wrap.cleanup_run_dir removes dirs older than SWE_RUN_TTL_SEC (default 7200) under SWE_RUN_DIR",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/async_wrap.py:35,81-101"
 },
 {
  "claim": "sample.jsonl has 6 records: 3 t15_repo_patch (swe_32k/64k/128k) and 3 t15_unittest_impl (ut_function); reward lookup key is extra_info.instance_id or reward_model.ground_truth; rows carry no tests/gold",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward/t15_code_reward.py:108"
 },
 {
  "claim": "All scripts in the checkout are mode -rw-r--r-- (no exec bit); preflight anticipates this and unittest_exec exec's UT_PYTHON directly",
  "evidence": "/scratch/r919a03/code_verl_test/sources/rl_code_v1/preflight.sh:45-49"
 }
]