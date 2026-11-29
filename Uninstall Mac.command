#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
"$PWD/.tools/runtime/venv/bin/python" "$PWD/helper/register.py" --uninstall
read -r -p 'Press Return to close.'
