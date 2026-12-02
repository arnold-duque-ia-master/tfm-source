@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
cd /d "%~dp0"
set MODELO=%1
if "%MODELO%"=="" set MODELO=codellama
set LOG=ajuste_%MODELO%.log
echo INICIO %date% %time% modelo=%MODELO% > %LOG%
echo == 1/6 tokens >> %LOG%
python -u entrenar_qlora.py --modelo %MODELO% --tokens >> %LOG% 2>&1 || goto error
echo == 2/6 entrenamiento %date% %time% >> %LOG%
python -u entrenar_qlora.py --modelo %MODELO% >> %LOG% 2>&1 || goto error
echo == 3/6 prediccion test %date% %time% >> %LOG%
python -u predecir.py --modelo %MODELO% >> %LOG% 2>&1 || goto error
echo == 4/6 prediccion reservado %date% %time% >> %LOG%
python -u predecir.py --modelo %MODELO% --particion reservado >> %LOG% 2>&1 || goto error
cd ..\evaluacion
echo == 5/6 evaluacion test %date% %time% >> ..\ajuste\%LOG%
python -u evaluar.py predicciones\%MODELO%-qlora\test.jsonl >> ..\ajuste\%LOG% 2>&1 || goto error
echo == 6/6 evaluacion reservado %date% %time% >> ..\ajuste\%LOG%
python -u evaluar.py predicciones\%MODELO%-qlora\reservado.jsonl >> ..\ajuste\%LOG% 2>&1 || goto error
echo FIN OK %date% %time% >> ..\ajuste\%LOG%
exit /b 0
:error
echo FIN ERROR %errorlevel% %date% %time% >> "%~dp0%LOG%"
exit /b 1
