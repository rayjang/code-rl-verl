# Coding-RL verl bundle v4-single (Qwen3-30B-A3B, SWE-smith + unit-test tracks, 난이도 표기 단일 데이터)

이 디렉터리 하나로 **실행 기반 코딩 RL(verl 0.9.0)** 을 다른 태스크와 함께 돌릴 수 있습니다.
데이터·인덱스·verifier·reward·rubric·컨테이너 이미지·샌드박스·검증 manifest·실행 스크립트가 모두 들어 있습니다.
생성 커밋: `GIT_COMMIT` 참고. 원본 프로젝트: `/scratch/r919a03/code_verl_test` (gpu48, KISTI Neuron).

## 0. 현재 상태 (2026-09-04)
* 정책 모델: `Qwen/Qwen3-30B-A3B-Instruct-2507` (HF snapshot `0d7cf239…`, 262k context). 이전 후보 Qwen1.5-MoE-A2.7B-Chat은 32k window라 64k/128k 저장소 프롬프트를 못 넣어 교체했습니다.
* 데이터: `data/curated_v4_single/dataset.parquet` — **6,634행 단일 파일, train/validation/test 구분 없음**, 모든 행에 Qwen3 base policy로 실측한 난이도(`extra_info.empirical_success_rate`, `difficulty`, `difficulty_score`, `train_recommended`)가 붙어 있습니다. 난이도 구간·태스크별 분포·사용법은 **`DATASET.md`** 를 보세요. (v3의 curated_v3 split은 `original_split` 컬럼으로만 남김; SWE는 `repo` 단위 group split 권장.)
* reward/verifier/rubric **기본값 = `rw_v001_baseline` / `vf_v002` / `rb_v001_code_hint`** (rl_code_v1 사다리를 그대로 포팅한 baseline). 최종 선택은 Stage D ablation(13 arm, 진행 중)·Stage E 뒤 `configs/reward/rw_final.yaml` 등으로 갱신될 예정이며, 그 전까지는 baseline을 쓰면 됩니다.

## 1. 디렉터리
```
data/curated_v4_single/dataset.parquet     verl 입력 단일 파일 (data_source, prompt, ability, reward_model, extra_info) — 6,634행
data/curated_v4_single/dataset.jsonl.gz    같은 내용 jsonl
data/curated_v4_single/instance_difficulty.csv, dataset_manifest.json, DATASET.md   난이도 요약/정의
data/index/*.jsonl                 채점용 인덱스 (테스트·gold·buggy_files; SWE 인덱스에는 f2p_effective/p2p_effective 포함)  -> RL_INDEX_DIR
environments/sif/*.sif             SWE-smith 저장소 이미지 19종 + python:3.11-slim (unit-test 샌드박스)          -> RL_SIF_DIR
environments/ut_venv/              샌드박스용 venv(pytest 8.3.4, numpy 2.2.1, sympy 1.13.3). .sif 안에 read-only bind 됨
environments/cache_v4/<iid>.tar    인스턴스별 base tree 캐시(브랜치 checkout + 테스트 복원 완료). 없으면 첫 채점 때 자동 생성
environments/manifests/            validation_swe.jsonl / validation_ut.jsonl (gold/empty 실행 검증 결과, effective test set)
environments/defs/, images_manifest.json  이미지 정의·digest (재현용)
verifier/                          diff parser, patch apply, SWE runner, unit-test runner(+in-container driver), anti-hacking, reward, rubric, RUSCA, verl entrypoint
rl/                                hierarchical sampler, RUSCA scaffold agent loop, DDCA advantage / gspo_tokenmean, patched verl entrypoint
configs/reward|verifier|rl|plans   reward 후보 16종, verifier 3종, agent loop 등록, 실험 plan
rubrics/                           rubric_v001_code_hint (scaffold only), rubric_v002_checkable
experiments/base_stageD_q3/overrides.txt   현재 학습 설정(Qwen3, 131k prompt, Ulysses SP=4, GSPO, LoRA r32) — 이걸 기준으로 시작하세요
scripts/                           launch_verl.sh(SLURM), experiment.py(레지스트리), autoresearch.py, measure_phat.py(난이도 실측), eval_arm_test.sh, export_adapter.sh, validate_environments.py, build_dataset.py ...
tests/verifier/                    verifier unit test 54개 (`pytest tests/verifier -q`)
docs/                              설계 문서 + smoke 측정치
multitask_reward_example.py        다른 태스크와 합칠 때의 reward dispatcher 예시
setup_env.sh, requirements-pinned.txt  파이썬 환경 재생성
```

## 2. 데이터 스키마 (요약 — 전체는 DATASET.md)
| task_type (extra_info) | data_source | train | 입력 | 출력 | 채점 |
|---|---|---|---|---|---|
| swe_patch (32k/64k/128k) | `t15_repo_patch` | 715 (train_recommended 632) | GitHub 이슈 + 저장소 스냅샷(18k–119k 토큰) | unified diff (```` ```diff ````) 또는 `<solution>` SEARCH/REPLACE | 이미지 컨테이너에서 F2P 통과율·P2P 회귀 |
| unittest_function | `t15_unittest_impl` | 2,620 (479) | 문제 설명(+테스트가 쓰는 이름) | ```` ```python ```` 블록 | 숨겨진 assert 개별 실행 |
| unittest_pytest | `t15_unittest_impl` | 2,012 (856) | 문제 설명(+import 이름) | solution.py | 숨겨진 pytest 파일 |
| unittest_stdio | `t15_unittest_impl` | 1,287 (625) | 입출력 형식 문제 | stdin→stdout 프로그램 | (stdin, stdout) 비교 |

`extra_info` 주요 필드: `instance_id`(채점 키), `variant_type`, `task_type`, `repo`, `base_commit`, `branch`(=instance_id), `environment_id`, `lang`, `rubrics`(scaffold 기준), `empirical_success_rate`(Qwen3 base, k=8), `n_f2p_effective`, `n_p2p_effective`, `data_quality_status`, `quality_flags`, `verifier_version`, `reward_version`, `rubric_version`, `dataset_version`, `prompt_tokens`.
이 버전은 난이도 필터를 적용하지 않고 전 행을 담았습니다. verl에 넣기 전에 `train_recommended`(0.05≤p̂≤0.95 또는 부분 신호 있음) 또는 원하는 `difficulty` 구간으로 직접 고르세요(예: `scripts/`의 pandas 한 줄, DATASET.md §5). `data.train_files`에는 걸러낸 parquet 경로를 지정합니다.

## 3. 실행 환경
* **컨테이너**: singularity/apptainer ≥ 4.x, fakeroot 불필요(이미지는 pull 완료본). 모든 채점은 `--containall --no-home --cleanenv --net --network=none --writable-tmpfs` 로 실행됩니다(네트워크 차단 검증됨).
* SWE: 인스턴스 트리는 `cache_v4/<instance_id>.tar` 를 풀어 host에서 `git apply`(strict, `--ignore-whitespace`) 후 `/testbed`에 bind → `pytest -rA <F2P+P2P(≤30)>`.
* Unit-test: `python_3.11-slim-bookworm.sif` + `ut_venv`(read-only bind) 안에서 rollout당 컨테이너 1회, assert별 subprocess + rlimit, always-true `__eq__` canary.
* 호스트 요구: git ≥ 2.3, GNU patch, singularity, python ≥ 3.10(채점 코드). GPU는 채점에 불필요.
* 이미지 재획득이 필요하면 `scripts/pull_images.sh`(Docker Hub `jyangballin/swesmith.*`), 샌드박스 재생성은 `scripts/build_ut_sandbox.sh`.

## 4. verl 연결 (필수 환경변수와 설정)
```bash
export ROOT=/path/to/this/bundle
export RL_INDEX_DIR=$ROOT/data/index          # 채점 인덱스 (없으면 unknown_instance -> infra_excluded)
export RL_SIF_DIR=$ROOT/environments/sif
export VERIFIER_CONFIG=$ROOT/configs/verifier/vf_v002.yaml
export REWARD_CONFIG=$ROOT/configs/reward/rw_v001_baseline.yaml
export RUBRIC_CONFIG=$ROOT/rubrics/rubric_v001_code_hint.yaml   # 선택
export VERIFIER_RUN_DIR=/tmp/$USER/verifier_run                 # 로컬 디스크
export VERIFIER_CONCURRENCY=6                                    # reward worker당 동시 컨테이너 수
export VERIFIER_LOG_JSONL=$EXP_DIR/instance_log.jsonl            # 샘플별 component 로그(선택)
export RUSCA_STEP_FILE=/tmp/$USER/rusca_step                     # agent loop가 step을 기록, reward가 stage 결정
export PYTHONPATH=$ROOT:$PYTHONPATH
```
verl 옵션(전체는 `experiments/base_stageD_q3/overrides.txt`):
```
reward.custom_reward_function.path=$ROOT/verifier/verl_reward.py  reward.custom_reward_function.name=compute_score
actor_rollout_ref.rollout.agent.default_agent_loop=rusca_scaffold_agent
actor_rollout_ref.rollout.agent.agent_loop_config_path=$ROOT/configs/rl/agent_loop_rusca.yaml
+actor_rollout_ref.rollout.custom.rusca.enable=True  +actor_rollout_ref.rollout.custom.rusca.total_steps=<총 step>
actor_rollout_ref.rollout.calculate_log_probs=False   # RUSCA: scaffold 조건부 log-prob를 old로 쓰면 안 됨
actor_rollout_ref.model.external_lib=rl.algos          # grpo_ddca / gspo_tokenmean 등록
data.max_prompt_length=131072  actor_rollout_ref.rollout.max_model_len=135168  ...ulysses_sequence_parallel_size=4 (32 heads로 나눠떨어지는 값)
+data.hier_sampler.task_key=data_source +data.hier_sampler.variant_key=variant_type (+task/variant weights)
```
* 진입점은 `python -m rl.main_ppo_code <overrides>` (stock `verl.trainer.main_ppo` + sampler·agent loop 등록). 다른 태스크와 합칠 때 우리 sampler가 필요 없으면 `data.hier_sampler` 를 빼고 stock 진입점을 써도 됩니다.
* **다른 태스크와 함께 학습**: reward는 `multitask_reward_example.py` 처럼 `data_source` 로 라우팅하고 키 집합을 합집합으로 고정하세요(verl은 첫 행 키로 지표 배열을 만듭니다). agent loop는 행별 `agent_name` 컬럼으로 고를 수 있습니다(코드 행 = `rusca_scaffold_agent`, 나머지 = `single_turn_agent`).
* reward dict(33키, 전 행 동일): `score`, `final_reward`, `answer_match`(=resolved 0/1, DDCA용), `score_before_overlong`, `patch_extraction_score`, `patch_format_score`, `patch_apply_score`, `f2p_score`, `f2p_frac`, `p2p_preservation_score`, `p2p_frac`, `rubric_score`, `rule_correctness_score`, `timeout_error_penalty`, `length_component`, `infra_excluded`(1이면 배치에서 제외 권장), `gated_out`, `err_kind`, `state`, `patch_fmt`, `parser`, `track`, `n_f2p`, `t_f2p`, `n_p2p`, `t_p2p`, `touched_files`, `hack_flags`, `reward_version`, `verifier_version`, `rubric_version`, `verify_runtime_s`, `rusca_step`.

## 5. 자원·성능 (gpu48 H200 141GB 실측)
* LoRA(attention q/k/v/o, r32/α64): 26.7M trainable. 단일 GPU HF forward/backward 8k 토큰 74.8 GiB, 32k 128 GiB → 131k 시퀀스는 **Ulysses SP=4 (4 GPU)** 필요. SP는 attention head 수(32)의 약수여야 합니다(6 불가).
* 호스트 메모리: 초기화 시 FSDP rank마다 30B 모델을 CPU에 올리므로 4 GPU 기준 ~500 GB 피크 → `--mem=720G` 권장. `rollout.load_format=safetensors` + `layered_summon=True` (LoRA만 동기화) 유지.
* vLLM은 `enforce_eager=True` (compile 경로에서 MoE+LoRA 커널 assert). `enable_prefix_caching=True`.
* step 비용(batch 24 × n=6, 4 GPU): 약 10–12분; 512행 검증 1회 ≈ 1시간(100k 프롬프트 greedy) → 검증 빈도는 낮게.
* 채점 비용: unit-test 0.5–2 s/샘플, SWE 1–6 s/샘플(캐시 트리), 최대 900 s timeout.

## 6. 빠른 확인
```bash
source .venv/bin/activate && python -m pytest tests/verifier -q          # 54 tests
RL_INDEX_DIR=$ROOT/data/index RL_SIF_DIR=$ROOT/environments/sif python -c "
from verifier.verl_reward import compute_score_dict as f
print(f('t15_unittest_impl','\`\`\`python\ndef add(a,b): return a+b\n\`\`\`','opencodeinstruct-1d6e25272db4',{'instance_id':'opencodeinstruct-1d6e25272db4'})['state'])"
sbatch scripts/run_validate_envs.sh    # (선택) 전체 환경 재검증: gold→resolved / empty→fail
```

## 7. 알려진 제한
* SWE-smith 64k/128k 프롬프트는 base policy 해결률이 1.5–6.5%이고 32k는 16% (test split, k=8). Unit-test는 base가 65–85%를 풀어 always-solved 행은 train에서 제외했습니다.
* R2E 120건은 test_patch가 없어 제외. 확장 unit-test 16,464행(`rl_code_v1` extended)은 난이도 미측정이라 미포함(`scripts/run_phat_ext.sh` 로 측정 후 `build_dataset.py --include_ext`).
* rubric은 scaffold(프롬프트 주입) 전용이 기본이며 reward에 넣는 후보(`rw_v012/v013`)는 ablation 중.
