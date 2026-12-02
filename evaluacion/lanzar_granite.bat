@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
set ARGS=%*
if "%ARGS%"=="" set ARGS=--particion test
echo INICIO %date% %time% args=%ARGS% > granite.log
where python >> granite.log 2>&1
python -c "import torch,sys;print(sys.version);print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)" >> granite.log 2>&1
python -u linea_base_granite.py %ARGS% >> granite.log 2>&1
echo FIN codigo %errorlevel% %date% %time% >> granite.log
