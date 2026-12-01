@echo off
cd /d "%~dp0"
echo Interface AutonoMe para teste na rede local
echo.
echo No computador: http://127.0.0.1:8080
echo Para colegas no mesmo Wi-Fi: http://192.168.15.152:8080
echo Configure o servidor da API no app para http://192.168.15.152:8000
echo Mantenha esta janela aberta durante o teste.
echo.
python -m http.server 8080 --bind 0.0.0.0 --directory "%~dp0fonte\android\assets"
pause
