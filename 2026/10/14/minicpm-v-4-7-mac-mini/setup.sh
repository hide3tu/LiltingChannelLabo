#!/bin/sh
# uv と AppleのCommand Line Toolsが必要。エンジンや重みはGitに含めない。
set -eu
MINICPM_ENGINE_REV=0b74404c9b3dfe2c6b11aebe0dd58fc23f133ee2
MINICPM_MODEL_REV=8716e5209f308fd53f197ccd7d50c6fdcc2dc37d
MINICPM_WORK="${MINICPM_WORK:-$HOME/.cache/lilting-experiments/minicpm-v47-runtime}"
MINICPM_MODEL_DIR="${MINICPM_MODEL_DIR:-$HOME/.cache/lilting-experiments/minicpm-v47}"
mkdir -p "$MINICPM_WORK"
uv venv "$MINICPM_WORK/venv"
uv pip install --python "$MINICPM_WORK/venv/bin/python" cmake==4.4.4 huggingface_hub==2.2.0 psutil==7.2.2
if [ ! -d "$MINICPM_WORK/llama.cpp-omni/.git" ]; then
  git clone --depth 1 https://github.com/OpenBMB/llama.cpp-omni.git "$MINICPM_WORK/llama.cpp-omni"
fi
git -C "$MINICPM_WORK/llama.cpp-omni" fetch --depth 1 origin "$MINICPM_ENGINE_REV"
git -C "$MINICPM_WORK/llama.cpp-omni" checkout --detach "$MINICPM_ENGINE_REV"
"$MINICPM_WORK/venv/bin/cmake" -S "$MINICPM_WORK/llama.cpp-omni" -B "$MINICPM_WORK/llama.cpp-omni/build" \
  -DCMAKE_BUILD_TYPE=Release -DGGML_METAL=ON -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF
"$MINICPM_WORK/venv/bin/cmake" --build "$MINICPM_WORK/llama.cpp-omni/build" --target llama-cli -j 4
"$MINICPM_WORK/venv/bin/hf" download tc-mb/MiniCPM-V-Apps-gguf \
  --revision "$MINICPM_MODEL_REV" --include 'MiniCPM-V-4.7-35B-A3B/*' --local-dir "$MINICPM_MODEL_DIR"
