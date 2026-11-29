#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root="$PWD"
runtime="$root/.tools/runtime"
mkdir -p "$runtime/uv"
case "$(uname -m)" in
  arm64) target=aarch64-apple-darwin; digest=e419bf07533bdbf48795fc793601c834dd79db57a8c49ce8e25cfe3a8639958d ;;
  x86_64) target=x86_64-apple-darwin; digest=153e03197588204c04fc4c81cc4bafbfa4280222a385e4ee36a87aeec0ae63b4 ;;
  *) echo 'Unsupported Mac architecture'; exit 1 ;;
esac
echo 'Installing private helper dependencies. No administrator rights needed.'
curl --fail --location --retry 3 "https://github.com/astral-sh/uv/releases/download/0.13.10/uv-$target.tar.gz" --output "$runtime/uv.tar.gz"
actual=$(shasum -a 256 "$runtime/uv.tar.gz" | awk '{print $1}')
[[ "$actual" == "$digest" ]] || { echo 'UV checksum mismatch'; exit 1; }
tar -xzf "$runtime/uv.tar.gz" -C "$runtime/uv" --strip-components=1
export UV_PYTHON_INSTALL_DIR="$runtime/python" UV_CACHE_DIR="$runtime/cache" UV_NO_MODIFY_PATH=1
if [[ ! -f "$runtime/venv/bin/python" ]]; then
  "$runtime/uv/uv" venv --managed-python --python 3.13 "$runtime/venv"
fi
"$runtime/uv/uv" pip install --python "$runtime/venv/bin/python" -r "$root/server/requirements.txt"
"$runtime/venv/bin/python" "$root/helper/configure.py"
echo 'Setup complete. Load the UniFetch folder at chrome://extensions, or reload the installed extension.'
if [[ -z "${CI:-}" ]]; then read -r -p 'Press Return to close.'; fi
