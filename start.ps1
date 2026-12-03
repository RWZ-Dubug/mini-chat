$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) { throw '请复制 .env.example 为 .env 并配置数据库密码与模型。' }
docker compose up -d --wait
if ($LASTEXITCODE -ne 0) { throw '数据库启动失败，请先启动 Docker Desktop。' }
& ./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
