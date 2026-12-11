#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v aria2c >/dev/null || { echo '请先执行 brew install aria2'; exit 1; }
MODEL_DIR="$PWD/models/withoutbg-openweights"
BASE_URL="${HF_ENDPOINT:-https://huggingface.co}/withoutbg/withoutbg-openweights-onnx/resolve/${HF_REVISION:-main}"
mkdir -p "$MODEL_DIR"
FILES=(
  withoutbg-open-weights-backbone.onnx
  withoutbg-open-weights.onnx
  birefnet-general.onnx
  withoutbg-open-weights-stroke-edit.onnx
  withoutbg-open-weights.onnx.json
  config.json
  LICENSE
  THIRD_PARTY_NOTICES.md
)
for FILE in "${FILES[@]}"; do
  if [[ -s "$MODEL_DIR/$FILE" && ! -e "$MODEL_DIR/$FILE.aria2" ]]; then
    echo "已存在，跳过: $FILE"
    continue
  fi
  aria2c -c -x 16 -s 16 -k 1M \
    --max-tries=10 --retry-wait=5 --connect-timeout=30 --timeout=60 \
    --file-allocation=none --auto-file-renaming=false --allow-overwrite=false \
    --summary-interval=5 --dir="$MODEL_DIR" --out="$FILE" "$BASE_URL/$FILE"
done
ls -lh "$MODEL_DIR"
du -sh "$MODEL_DIR"
echo '下载结束；请运行 python test.py 验证 SDK 与模型兼容性。'
