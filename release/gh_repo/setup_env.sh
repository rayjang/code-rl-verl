#!/bin/bash
# Recreate the Python environment used for training/verification (verl 0.9.0 + vLLM 0.24.0 + torch 2.11 cu130).
# Needs: CUDA 13.0 driver (>= 580), internet (pypi + pytorch cu130 index), ~40 GB disk. flash-attn is built from source (~2.5 h on 48 cores)
#   bash setup_env.sh            -> creates ./.venv next to this file
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$HERE"
command -v uv >/dev/null || pip install --user uv
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install "vllm==0.24.0"                         # pins torch 2.11.0+cu130 via the pytorch index
uv pip install "verl==0.9.0" peft openpyxl pandas pyarrow "tensordict>=0.8.0,<=0.10.0,!=0.9.0" wandb tensorboard liger-kernel pytest pyyaml unidiff \
               "TransferQueue==0.1.8" codetiming dill hydra-core pylatexenc torchdata latex2sympy2_extended math_verify packaging uvicorn fastapi "ray[default]" wheel ninja psutil setuptools
# flash-attn 2.8.3 for torch 2.11 (no prebuilt wheel): run on a GPU node with CUDA_HOME set, e.g. sbatch scripts/build_flash_attn.sh
echo "venv ready: $HERE/.venv  (now build flash-attn: sbatch scripts/build_flash_attn.sh)"
