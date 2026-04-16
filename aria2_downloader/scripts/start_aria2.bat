@echo off
REM 启动 aria2c RPC 服务器脚本 (Windows)

echo === 启动 aria2c RPC 服务器 ===
echo.

REM 检查 aria2c 是否安装
where aria2c >nul 2>&1
if errorlevel 1 (
    echo 错误: aria2c 未找到，请先安装 aria2c
    echo.
    echo 安装方法:
    echo 1. 访问 https://github.com/aria2/aria2/releases
    echo 2. 下载最新版本的 aria2-*-win-*.zip
    echo 3. 解压并将 aria2c.exe 所在目录添加到 PATH 环境变量
    echo.
    echo 或者使用 Chocolatey 安装:
    echo   choco install aria2
    echo.
    pause
    exit /b 1
)

REM 检查配置文件
set CONFIG_DIR=%USERPROFILE%\.config\aria2_downloader
set CONFIG_FILE=%CONFIG_DIR%\aria2.conf

if not exist "%CONFIG_FILE%" (
    echo 配置文件不存在: %CONFIG_FILE%
    echo 正在创建默认配置...
    
    if not exist "%CONFIG_DIR%" (
        mkdir "%CONFIG_DIR%"
    )
    
    REM 创建默认配置文件
    (
        echo # aria2c 配置文件
        echo dir=%USERPROFILE%\Downloads
        echo continue=true
        echo max-concurrent-downloads=5
        echo max-connection-per-server=16
        echo split=5
        echo min-split-size=20M
        echo enable-rpc=true
        echo rpc-listen-all=true
        echo rpc-listen-port=6800
        echo rpc-allow-origin-all=true
    ) > "%CONFIG_FILE%"
    
    echo 已创建默认配置文件: %CONFIG_FILE%
)

REM 检查 aria2c 是否已经在运行
tasklist /FI "IMAGENAME eq aria2c.exe" 2>nul | find /I "aria2c.exe" >nul
if not errorlevel 1 (
    echo aria2c 已经在运行
    echo.
    set /p restart="是否要停止并重启 aria2c? (y/N): "
    if /i "%restart%"=="y" (
        echo 停止 aria2c...
        taskkill /F /IM aria2c.exe >nul 2>&1
        timeout /t 2 /nobreak >nul
    ) else (
        echo 使用现有 aria2c 进程
        pause
        exit /b 0
    )
)

REM 启动 aria2c
echo 启动 aria2c...
echo 配置文件: %CONFIG_FILE%
echo RPC 端口: 6800
echo.

REM 在后台启动 aria2c
start /B aria2c --conf-path="%CONFIG_FILE%" --daemon=true

REM 检查是否启动成功
timeout /t 2 /nobreak >nul
tasklist /FI "IMAGENAME eq aria2c.exe" 2>nul | find /I "aria2c.exe" >nul
if not errorlevel 1 (
    for /f "tokens=2" %%i in ('tasklist /FI "IMAGENAME eq aria2c.exe" 2^>nul ^| find /I "aria2c.exe"') do set PID=%%i
    echo ✅ aria2c 启动成功 (PID: %PID%)
    echo.
    echo RPC 服务器信息:
    echo   地址: http://localhost:6800/jsonrpc
    echo   端口: 6800
    echo.
    echo 可以使用以下命令测试连接:
    echo   curl http://localhost:6800/jsonrpc -X POST -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"aria2.getVersion\"}"
    echo.
    echo 停止 aria2c:
    echo   taskkill /F /IM aria2c.exe
    echo   或使用脚本: scripts\stop_aria2.bat
) else (
    echo ❌ aria2c 启动失败
    echo 请检查配置文件: %CONFIG_FILE%
    echo 手动启动命令:
    echo   aria2c --conf-path="%CONFIG_FILE%"
    pause
    exit /b 1
)

REM 创建停止脚本
(
    echo @echo off
    echo REM 停止 aria2c 服务器
    echo.
    echo echo 停止 aria2c...
    echo tasklist /FI "IMAGENAME eq aria2c.exe" 2^>nul ^| find /I "aria2c.exe" ^>nul
    echo if not errorlevel 1 (
    echo     taskkill /F /IM aria2c.exe
    echo     echo aria2c 已停止
    echo ) else (
    echo     echo aria2c 未在运行
    echo )
    echo pause
) > "%~dp0stop_aria2.bat"

echo 停止脚本已创建: scripts\stop_aria2.bat
echo.
pause