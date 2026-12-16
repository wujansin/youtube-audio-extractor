#!/bin/sh
# 背景啟動 bgutil PO token provider（127.0.0.1:4416），再啟動 API
cd /opt/bgutil/server && node build/main.js &
cd /app
exec uvicorn app:app --host 0.0.0.0 --port "${PORT:-8000}"
