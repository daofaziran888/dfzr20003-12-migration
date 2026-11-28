#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
if .venv/bin/python -m pip --version >/dev/null 2>&1; then
  .venv/bin/python -m pip install -q -r requirements.txt
else
  echo "当前虚拟环境未提供 pip，跳过依赖安装并使用已预装依赖启动"
fi
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
