@echo off
rem Start backend + frontend in two windows. Keep both windows open.
cd /d "%~dp0"
start "campus-rag backend" powershell -NoExit -Command "cd '%~dp0'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
start "campus-rag frontend" powershell -NoExit -Command "cd '%~dp0miniapp'; npm run dev:h5"
echo Two windows opened: backend(8000) and frontend(5173)
timeout /t 3 >nul
