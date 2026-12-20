#!/bin/bash
# Apple Silicon • Qwen2.5-7B-Instruct Q4_K_M • llama.cpp b13523
set -euo pipefail
umask 077
[[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] || { echo '请使用 Apple Silicon Mac 的原生终端。'; exit 1; }
here="$(cd "$(dirname "$0")" && pwd)"
python3 -c 'import sys; assert sys.version_info >= (3,8)' || { echo '需要 Python 3.8+'; exit 1; }
cd "$HOME"
mkdir -p "Library/Application Support/TabulaRasa/Qwen7B"
cd "Library/Application Support/TabulaRasa/Qwen7B"
addr=http://127.0.0.1:18087
if /usr/bin/nc -z 127.0.0.1 18087; then echo "端口 18087 已占用，请检查是否已经启动。"; exit 1; fi
verify() { echo "$2  $1" | /usr/bin/shasum -a 256 -c -; }
download() {
  if [[ -f "$1" ]] && verify "$1" "$2"; then return; fi
  /usr/bin/curl -fL --retry 4 --proto '=https' --proto-redir '=https' -C - -o "$1.part" "$3"
  verify "$1.part" "$2" || { mv "$1.part" "$1.invalid-$$"; echo '下载校验失败。请重新运行。'; exit 1; }
  mv "$1.part" "$1"
}
download mac.tgz 66414682d9c2cc6815ece5b824d95eb7733ba0ef131e06caa1e7be7fa318efcb https://github.com/ggml-org/llama.cpp/releases/download/b13523/llama-b13523-bin-macos-arm64.tar.gz
download qwen.gguf 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730 https://registry.ollama.ai/v2/library/qwen2.5/blobs/sha256:2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730
/usr/bin/tar -xzf mac.tgz
./llama-b13523/llama-server -m qwen.gguf --alias qwen2.5-7b --host 127.0.0.1 --port 18087 --cors-origins localhost -c 4096 -np 1 -ngl 99 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
trap 'exit 130' INT TERM HUP
for ((i=0;i<120;i++)); do
  kill -0 "$pid" || exit 1
  if /usr/bin/curl -fs "$addr/health" >/dev/null; then
    if [[ "${ISLAND_COMPARE:-0}" == 1 ]]; then
      src=Evolva-Island-v8/world.json
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v7/world.json; fi
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v6/world.json; fi
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v5/world.json; fi
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v4/world.json; fi
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v3/world.json; fi
      if [[ ! -f "$src" ]]; then src=Evolva-Island-v2/world.json; fi
      [[ -f "$src" ]] || { echo '未发现存档'; exit 1; }
      src="$PWD/$src"
      dest="$(mktemp -d "$PWD/SurvivalTest.XXXXXX")"
      cd "$dest"
      echo "只读快照试验，输出目录 $dest"
      if [[ "${TRIAL_ONLY:-0}" == 1 ]]; then
        ISLAND_PORT=18087 python3 -u "$here/compare.py" "$src" --walk
      else
        ISLAND_PORT=18087 python3 -u "$here/compare.py" "$src" "${ISLAND_NAME:-Evolva}"
      fi
    else
      python3 -u "$here/island.py"
    fi
    exit 0
  fi
  sleep 1
done
echo '模型加载超时'
exit 1
