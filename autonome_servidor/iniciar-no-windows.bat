@echo off
cd /d "%~dp0"
echo Instalando o Flask (so na primeira vez)...
python -m pip install flask
echo.
echo Para testar neste computador: http://127.0.0.1:8000
echo Para celulares na mesma rede Wi-Fi: http://IPV4-DO-COMPUTADOR:8000
echo.
python app.py --host 0.0.0.0 --port 8000
pause
