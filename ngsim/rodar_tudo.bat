@echo off
REM Roda o experimento completo do TCC II (500 replicas). Clique duas vezes ou rode no Prompt.
REM Parametros opcionais: rodar_tudo.bat --reps 10   (teste rapido)
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)
%PY% -m pip install -r requirements.txt
%PY% rodar_tudo.py %*
pause
