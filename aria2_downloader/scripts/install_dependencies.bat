@echo off
REM aria2_downloader 依赖安装脚本 (Windows)
REM 需要以管理员权限运行

echo === aria2_downloader 依赖安装脚本 ===
echo.

REM 检查 Python
echo 检查 Python 版本...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8 或更高版本
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查 pip
echo 检查 pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo pip 未找到，尝试安装...
    python -m ensurepip --default-pip
)

REM 安装 Python 依赖
echo 安装 Python 依赖...
python -m pip install -r ..\requirements.txt

REM 检查 aria2c
echo 检查 aria2c...
where aria2c >nul 2>&1
if errorlevel 1 (
    echo aria2c 未找到，需要手动安装
    echo.
    echo 安装步骤:
    echo 1. 访问 https://github.com/aria2/aria2/releases
    echo 2. 下载最新版本的 aria2-*-win-*.zip
    echo 3. 解压到任意目录（如 C:\aria2）
    echo 4. 将 aria2c.exe 所在目录添加到系统 PATH 环境变量
    echo.
    echo 或者使用 Chocolatey 安装:
    echo   choco install aria2
    echo.
    pause
) else (
    echo aria2c 已安装
    aria2c --version | findstr /C:"aria2 version"
)

REM 创建配置目录
echo 创建配置目录...
if not exist "%USERPROFILE%\.config\aria2_downloader" (
    mkdir "%USERPROFILE%\.config\aria2_downloader"
)

REM 复制默认配置文件
echo 复制配置文件...
if exist "..\config\default_config.yaml" (
    copy "..\config\default_config.yaml" "%USERPROFILE%\.config\aria2_downloader\config.yaml"
    echo 配置文件已复制到 %USERPROFILE%\.config\aria2_downloader\config.yaml
)

if exist "..\config\aria2.conf" (
    copy "..\config\aria2.conf" "%USERPROFILE%\.config\aria2_downloader\aria2.conf"
    echo aria2 配置文件已复制到 %USERPROFILE%\.config\aria2_downloader\aria2.conf
)

echo.
echo === 安装完成 ===
echo.
echo 下一步:
echo 1. 运行程序: python src\main.py
echo 2. 或使用打包版本
echo.
echo 如果需要，可以编辑配置文件:
echo   %USERPROFILE%\.config\aria2_downloader\config.yaml
echo   %USERPROFILE%\.config\aria2_downloader\aria2.conf
echo.
pause