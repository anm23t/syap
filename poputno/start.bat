@echo off
cd /d "%~dp0"
docker compose up -d --build --wait --wait-timeout 240
if errorlevel 1 (
  echo Check Docker Desktop and run docker compose logs
  pause
  exit /b 1
)
for /f "delims=" %%i in ('docker compose port api 8000') do start "" "http://%%i/"
