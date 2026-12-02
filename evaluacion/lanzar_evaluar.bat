@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
set ARGS=%*
if "%ARGS%"=="" set ARGS=predicciones\granite-8b\test.jsonl
echo INICIO %date% %time% args=%ARGS% > evaluar.log
python -u evaluar.py %ARGS% >> evaluar.log 2>&1
echo FIN codigo %errorlevel% %date% %time% >> evaluar.log
