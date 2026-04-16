#!/bin/bash

# aria2_downloader 依赖安装脚本
# 适用于 Linux/macOS 系统

set -e

echo "=== aria2_downloader 依赖安装脚本 ==="
echo ""

# 检查 Python 版本
echo "检查 Python 版本..."
python_version=$(python3 --version 2>/dev/null | cut -d' ' -f2)
if [ -z "$python_version" ]; then
    echo "错误: 未找到 Python3，请先安装 Python 3.8 或更高版本"
    exit 1
fi

echo "Python 版本: $python_version"

# 检查 pip
echo "检查 pip..."
if ! command -v pip3 &> /dev/null; then
    echo "pip3 未找到，尝试安装..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get update
        sudo apt-get install -y python3-pip
    elif command -v yum &> /dev/null; then
        sudo yum install -y python3-pip
    elif command -v brew &> /dev/null; then
        brew install python3
    else
        echo "请手动安装 pip3"
        exit 1
    fi
fi

# 安装 Python 依赖
echo "安装 Python 依赖..."
pip3 install -r ../requirements.txt

# 检查 aria2c
echo "检查 aria2c..."
if ! command -v aria2c &> /dev/null; then
    echo "aria2c 未找到，尝试安装..."
    
    # 检测操作系统
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v apt-get &> /dev/null; then
            # Debian/Ubuntu
            sudo apt-get update
            sudo apt-get install -y aria2
        elif command -v yum &> /dev/null; then
            # RHEL/CentOS/Fedora
            sudo yum install -y aria2
        elif command -v pacman &> /dev/null; then
            # Arch Linux
            sudo pacman -S aria2
        elif command -v zypper &> /dev/null; then
            # openSUSE
            sudo zypper install aria2
        else
            echo "请手动安装 aria2: https://aria2.github.io/"
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew install aria2
        else
            echo "请先安装 Homebrew，然后运行: brew install aria2"
        fi
    elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        # Windows (Git Bash/Cygwin)
        echo "Windows 系统请手动安装 aria2c:"
        echo "1. 访问 https://github.com/aria2/aria2/releases"
        echo "2. 下载最新版本的 aria2-*.zip"
        echo "3. 解压并将 aria2c.exe 添加到 PATH 环境变量"
    else
        echo "未知操作系统，请手动安装 aria2"
    fi
else
    echo "aria2c 已安装: $(aria2c --version | head -n1)"
fi

# 创建配置目录
echo "创建配置目录..."
mkdir -p ~/.config/aria2_downloader

# 复制默认配置文件
echo "复制配置文件..."
if [ -f "../config/default_config.yaml" ]; then
    cp ../config/default_config.yaml ~/.config/aria2_downloader/config.yaml
    echo "配置文件已复制到 ~/.config/aria2_downloader/config.yaml"
fi

if [ -f "../config/aria2.conf" ]; then
    cp ../config/aria2.conf ~/.config/aria2_downloader/aria2.conf
    echo "aria2 配置文件已复制到 ~/.config/aria2_downloader/aria2.conf"
fi

echo ""
echo "=== 安装完成 ==="
echo ""
echo "下一步:"
echo "1. 运行程序: python3 src/main.py"
echo "2. 或使用打包版本: 运行 scripts/start_aria2.sh 启动 aria2c 服务"
echo ""
echo "如果需要，可以编辑配置文件:"
echo "  ~/.config/aria2_downloader/config.yaml"
echo "  ~/.config/aria2_downloader/aria2.conf"