@echo off
title Oxyopes
cd /d "%~dp0"

python -c "import playwright, PIL, oxyopes" 2>nul
if errorlevel 1 (
  echo Primera vez: instalando dependencias...
  python -m pip install -e . || goto fallo
  python -m playwright install chromium || goto fallo
)

rem Sin consola: la app se apaga sola al cerrar su ventana
where pythonw >nul 2>nul
if errorlevel 1 (
  python -m oxyopes
) else (
  start "" pythonw -m oxyopes
)
exit /b

:fallo
echo.
echo No se pudo instalar. Revisa que Python 3.11+ este en el PATH.
pause
