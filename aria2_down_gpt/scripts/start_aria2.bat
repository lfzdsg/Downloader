@echo off
setlocal
cd /d "%~dp0\.."

set ARIA2=%cd%\vendor\aria2\aria2c.exe
if not exist "%ARIA2%" (
    echo aria2c not found: %ARIA2%
    echo Please put aria2c.exe in vendor\aria2 first.
    pause
    exit /b 1
)

"%ARIA2%" --conf-path="%cd%\config\aria2.conf" --enable-rpc=true --rpc-listen-port=6800
