# 실행 환경 — 이미지 준비와 함정

두 트랙이 서로 다른 실행 환경을 씁니다.

| 트랙 | 인스턴스 | 이미지 | 준비 방법 |
|---|--:|---|---|
| `t15_repo_patch` (SWE) | 751 | **19종** (저장소당 1개) | Docker Hub 에서 pull |
| `t15_unittest_impl` | ~5,900 | **1개** (범용 파이썬) | `.def` / `Dockerfile` 로 직접 빌드 |

## 0. 한 줄로 끝내기

빈 리눅스 서버에서:

```bash
DEST=/data/docker-env bash rl_v1/env/bootstrap_swe.sh
```

사전점검 → 이미지 목록 검증 → pull → 경로 치환 → **gold/empty 실행 검증**까지
한 번에 돕니다. 실패하면 원인별 확인 순서를 출력합니다.

### 이미지 19종은 실재를 확인했습니다

`docker` 없이 레지스트리 API 로 19종 전부 조회했습니다 (`env/verify_images.py`).

| | |
|---|---|
| 확인 | **19/19종** (매니페스트 조회 성공) |
| 압축 합계 | **24.0 GiB** |
| `.sif` 예상 | **36~60 GiB** (압축 해제 배율 1.5~2.5) |
| 권장 여유 공간 | 80 GiB |

결과는 `data/index/images_manifest.json` 에 다이제스트까지 들어 있습니다.
목록에 오타가 하나라도 있으면 그 저장소의 인스턴스 전부가 `err="sif 없음"` 이
되고 그건 인프라 실패로 분류돼 **학습이 조용히 멈추므로**, pull 전에 거릅니다.

---

## 1. 단위테스트 트랙 — 이미지 1개

저장소별 이미지가 필요 없습니다. 문제가 자립 실행되므로 파이썬 + pytest 만 있으면
전 인스턴스가 돕니다.

```bash
cd rl_v1/env

# Apptainer/Singularity (HPC)
apptainer build t15_unittest.sif unittest.def

# 또는 Docker → sif
docker build -f Dockerfile.unittest -t t15-unittest:1.0 .
apptainer build t15_unittest.sif docker-daemon://t15-unittest:1.0
```

### 실행 — 격리 옵션이 본체입니다

이미지가 격리를 만드는 게 아니라 **실행 옵션**이 만듭니다. 옵션 없이 돌리면
모델이 낸 임의 코드가 학습 노드에서 그대로 실행됩니다.

```bash
apptainer exec \
  --net --network=none \        # 네트워크 차단
  --containall \                # 호스트 $HOME·env 상속 차단
  --writable-tmpfs \            # rootfs 읽기전용, 쓰기는 tmpfs
  --bind "$PWD/rl_v1:/rl:ro" \
  t15_unittest.sif python /rl/reward/unittest_exec.py
```

Docker 라면:

```bash
docker run --rm --network=none --read-only \
  --tmpfs /work:size=256m --cpus=1 --memory=1g --pids-limit=256 \
  -v "$PWD/rl_v1:/rl:ro" t15-unittest:1.0
```

프로세스 단위 rlimit(메모리·프로세스 수·파일 크기)은 `unittest_exec.py` 가 추가로
겁니다. 다만 **2차 방어**일 뿐입니다.

### 이미지에 넣은 것과 뺀 것

`requirements.unittest.txt` 는 `pytest` / `numpy` / `sympy` 뿐입니다.
넓힐수록 이미지가 커지고, 무엇보다 **서드파티 pytest 플러그인이 채점에 끼어들 위험**이
늘어납니다. 실제로 로컬 검증 중 깨진 `anyio` 플러그인 하나가 pytest 를 기동
단계에서 죽여 전 인스턴스가 0점이 됐습니다. 그래서 이미지와 실행기 양쪽에
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` 을 걸어두었습니다.

---

## 2. SWE 트랙 — Docker Hub 에서 19종

이미지는 SWE-smith 원저자 계정의 공개본(`jyangballin/swesmith.*`)이라 `.sif` 를
옮길 필요가 없습니다. 목록과 스크립트만 있으면 됩니다.

```bash
cd rl_v1/env
DEST=/scratch/rl/docker-env/swe_smith ./pull_swesmith_images.sh
```

**19종**입니다(키트의 90종 중 15종만 겹칩니다). 저장소당 이미지 1개 · 인스턴스별
git 브랜치라는 SWE-smith 규칙을 그대로 따릅니다:

```
image   jyangballin/swesmith.x86_64.<repo_tag>
branch  origin/<instance_id>     ← 버그 상태
main                             ← 클린 상태 (테스트 파일 복원용)
sif     <basename>.sif           ← docker://<image_name> 의 basename
```

내려받은 뒤 인덱스의 `sif` 절대경로를 실제 위치로 맞춥니다:

```bash
RL_SIF_ROOT=/scratch/rl/docker-env CHECK=1 python retarget_sif_paths.py
```

경로가 안 맞으면 전 인스턴스가 `err="sif 없음"` 이 되고, 그건 인프라 실패로
분류돼 보상에서 제외되므로 **학습이 조용히 멈춥니다**. `CHECK=1` 이 실제 파일
존재까지 확인합니다.

### R2E 트랙 (120건) — 기본 제외

`t15_code_r2e.*` 는 이미지 계열이 다르고(`namanjain12/*_final`) 실행 하네스도
`kind="gym"` 경로라 `test_patch` 가 필요합니다. **이 데이터셋에는 `test_patch` 가
없어 지금 상태로는 실행채점이 안 됩니다.** 인덱스는 함께 넣었지만 학습 parquet 에는
넣지 않았습니다. 쓰시려면 R2E-Gym 원본에서 `test_patch` 를 조인해야 합니다.

---

## 3. ⚠ 패치 방향 — 가장 위험한 함정

**이 데이터셋의 `gold_patch` 는 참고 키트와 방향이 반대입니다.**

| | 방향 | gold 로 쓸 때 |
|---|---|---|
| 키트 `swe_smith_t15.full.jsonl` 의 `patch` | 버그 주입 (clean→bug) | `reverse=True` |
| **이 데이터셋의 `gold_patch`** | **수정 (buggy→fixed)** | **`reverse=False`** |

레코드마다 `patch_direction: "fix"` 를 박아두었고, `t15_code_judge.judge()` 는
`reverse=False` 로 호출합니다. 섞으면 **gold 가 조용히 0점**이 되고, 오류 메시지도
안 나옵니다 — "모델이 못 푼다"로 위장되는 그 실패 유형입니다.

이미지를 받은 직후 반드시:

```bash
MODE=exec TRACK=swe N=10 python harness/t15_code_harness.py
```

gold 가 전부 `resolved=True`, empty 가 전부 `False` 여야 합니다.

---

## 4. 그 밖의 함정 (키트 §9 + 이번에 확인한 것)

1. **ANSI 오채점** — 저장소 설정이 색상을 강제하면 pytest 요약이 이스케이프로
   감싸여 정규식이 전부 불일치합니다. `swe_exec_v2.py` 수정본이 선제거하고 있고,
   `unittest_exec.py` 도 같은 방어를 넣었습니다. **다른 파서를 새로 짜면 같은
   함정을 다시 밟습니다.**
2. **채점이 안 됐는데 0점** — pytest 가 기동조차 못 하면 케이스가 0개 파싱되는데,
   이것을 "전부 실패"로 처리하면 전 롤아웃이 조용히 0이 됩니다. `unittest_exec.py`
   는 pytest 수집 요약(`collected N items`)이 없으면 `err="exec_error"`(인프라)로
   분류합니다.
3. **`git archive | tar` 는 파이프 종료코드가 tar 것**이라 브랜치가 없어도
   `returncode == 0` 이 됩니다. 추출 결과를 별도로 확인해야 합니다.
4. **P2P 는 상위 30개만** 봅니다. 회귀를 전부 잡지 못합니다(보상 설계 §2-4 참조).
5. **`_run2/` 임시 디렉터리가 무한히 쌓입니다.** 주기적 정리가 필요합니다.
6. **로그인 노드에서 컨테이너를 돌리지 마세요** — `srun --jobid=<JOBID> --overlap` 경유.
7. **동기 `subprocess.run` 을 그대로 부르면 이벤트 루프가 막힙니다.** 판정기는
   동기 함수로 두었으니 호출측에서 `run_in_executor` 로 감싸고 동시 실행 수를
   제한하세요(키트 §7 "우리가 감쌀 것").

---

## 5. 컨테이너 없이 실행경로 검증하기

이미지 24 GiB 를 받기 전에, 그리고 컨테이너 런타임이 없는 자리에서도
**파이프라인 자체**를 확인할 수 있게 로컬 백엔드를 넣었습니다.

```bash
python rl_v1/harness/make_swe_fixture.py            # 합성 swe-smith 저장소 생성
RL_INDEX_DIR=build/swe_fixture/index \
  MODE=exec TRACK=swe N=1 python rl_v1/harness/t15_code_harness.py
```

합성 저장소는 swe-smith 규칙을 그대로 따릅니다 — `main` 은 클린 + 테스트 있음,
`<instance_id>` 브랜치는 버그 + **테스트 파일 제거**. 그래서
`git archive origin/<iid>` → `git archive main -- <test files>` 복원 경로가
실제로 돌아갑니다.

`reward/swe_exec_local.py` 는 `run_one` 과 **같은 순서**를 밟고 판정 함수
(`_pytest_parse`, `_clean_ids`)를 **그대로 재사용**합니다. 컨테이너판과 다른 것은
감싸는 것뿐입니다(singularity exec 대신 로컬 프로세스).

> ⚠ **격리가 없습니다.** 학습 채점에 쓰지 마세요. `exec_backend: "local"` 인
> 인스턴스나 `SWE_BACKEND=local` 일 때만 켜집니다.

이것으로 확인한 것: 브랜치 추출 · 테스트 복원 · 패치 적용(git apply → patch 폴백)
· pytest 파싱 · F2P/P2P 판정 · 보상 사다리. **확인 못 한 것은 singularity 호출
자체뿐**입니다.

### 이 검증에서 실제로 잡은 함정 3가지

셋 다 "조용히 전부 오답" 계열이라 그대로 두면 학습이 망가집니다.

| 함정 | 증상 | 조치 |
|---|---|---|
| `subprocess(text=True)` 인코딩 | 비 UTF-8 로케일에서 디코딩이 **백그라운드 스레드에서** 실패 → `stdout=None`, 예외 전파 안 됨 | 전 호출에 `encoding="utf-8", errors="replace"` 명시 |
| `core.autocrlf=true` | `git archive` 가 CRLF 로 뱉어 LF 패치가 전부 `patch_apply_fail` | git 호출에 `-c core.autocrlf=false -c core.eol=lf` |
| 손으로 쓴 hunk 헤더 | 줄 수가 틀리면 git apply·patch 둘 다 거부 | gold diff 는 `git diff` 가 만들게 함 |

ANSI 오채점 방어는 파서 단위로 회귀 검사에 넣었습니다(`check_ansi`). 색이 붙은
요약과 안 붙은 요약 양쪽에서 같은 판정이 나오는지 매 실행 확인합니다. CLI
`--color=no` 만으로는 부족합니다 — 플러그인이 색을 다시 붙일 수 있어 파서가 막아야 합니다.

---

## 6. 비용

키트 실측 기준 SWE 1건이 warm cache 에서 1.8~12.5초(중앙값 ~6초)입니다.
단위테스트 트랙은 인스턴스당 테스트 수만큼 서브프로세스를 띄우므로
**이 자리에서 실측: 12 워커로 6,158건 gold 검증에 약 8분** — 건당 ~1초입니다.

배치 104 × `rollout.n=8` = 832 응답 기준, 24 병렬이면 코드 비중 15%에서
step 당 +0.5분 수준입니다. 실행채점은 병목이 아닙니다.

`timeout=900` 은 병리적 케이스 상한으로 남겨두세요. 줄이면 느린 저장소가
조용히 오답 처리됩니다.
