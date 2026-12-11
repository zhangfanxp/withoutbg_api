#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v uv >/dev/null || { echo '请先执行 brew install uv aria2'; exit 1; }
uv python install 3.12
if [ ! -x .venv/bin/python ]; then
  uv venv --python 3.12
fi
uv pip install --python .venv/bin/python -r requirements.txt
mkdir -p models input output
if [ ! -f .env ]; then
  cp .env.example .env
fi
.venv/bin/python -c 'from withoutbg import WithoutBG; import onnxruntime as ort; print("SDK OK; available providers:", ort.get_available_providers())'
echo '环境已配置；如尚未下载模型，请执行 bash download_models.sh'
