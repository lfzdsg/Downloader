# aria2_downloader 安装指南

本文档提供 aria2_downloader 的详细安装说明，包括系统要求、依赖安装、配置步骤和故障排除。

## 目录

1. [系统要求](#系统要求)
2. [快速开始](#快速开始)
3. [详细安装步骤](#详细安装步骤)
   - [Windows 安装](#windows-安装)
   - [macOS 安装](#macos-安装)
   - [Linux 安装](#linux-安装)
4. [配置 aria2c](#配置-aria2c)
5. [运行应用程序](#运行应用程序)
6. [故障排除](#故障排除)
7. [高级配置](#高级配置)

## 系统要求

### 最低要求
- **操作系统**: Windows 10/11, macOS 10.15+, Ubuntu 18.04+ 或其他现代 Linux 发行版
- **Python**: 3.8 或更高版本
- **内存**: 至少 2GB RAM
- **磁盘空间**: 至少 100MB 可用空间

### 推荐配置
- **操作系统**: Windows 11, macOS 12+, Ubuntu 20.04+
- **Python**: 3.9 或更高版本
- **内存**: 4GB RAM 或更多
- **磁盘空间**: 500MB 以上可用空间

## 快速开始

对于有经验的用户，以下是快速安装步骤：

```bash
# 1. 克隆项目
git clone https://github.com/yourusername/aria2_downloader.git
cd aria2_downloader

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 安装 aria2c（根据操作系统）
# Windows: 下载 aria2c.exe 并添加到 PATH
# macOS: brew install aria2
# Linux: sudo apt install aria2

# 4. 运行程序
python src/main.py
```

## 详细安装步骤

### Windows 安装

#### 步骤 1: 安装 Python
1. 访问 [Python 官网](https://www.python.org/downloads/)
2. 下载 Python 3.8+ 安装程序
3. 运行安装程序，**务必勾选 "Add Python to PATH"**
4. 验证安装：打开命令提示符，输入 `python --version`

#### 步骤 2: 安装 aria2c
1. 访问 [aria2 发布页面](https://github.com/aria2/aria2/releases)
2. 下载最新版本的 `aria2-*-win-64bit-build1.zip`
3. 解压到 `C:\Program Files\aria2\` 或任意目录
4. 将 `aria2c.exe` 所在目录添加到系统 PATH：
   - 右键点击"此电脑" → "属性" → "高级系统设置"
   - 点击"环境变量"
   - 在"系统变量"中找到 Path，点击"编辑"
   - 点击"新建"，添加 aria2c.exe 所在目录路径
   - 点击"确定"保存所有更改
5. 验证安装：打开命令提示符，输入 `aria2c --version`

#### 步骤 3: 安装项目依赖
```cmd
cd aria2_downloader
pip install -r requirements.txt
```

### macOS 安装

#### 步骤 1: 安装 Homebrew（如果尚未安装）
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### 步骤 2: 安装 Python 和 aria2c
```bash
# 安装 Python
brew install python

# 安装 aria2c
brew install aria2

# 验证安装
python3 --version
aria2c --version
```

#### 步骤 3: 安装项目依赖
```bash
cd aria2_downloader
pip3 install -r requirements.txt
```

### Linux 安装

#### Ubuntu/Debian
```bash
# 更新包管理器
sudo apt update
sudo apt upgrade -y

# 安装 Python 3 和 pip
sudo apt install python3 python3-pip python3-venv

# 安装 aria2c
sudo apt install aria2

# 安装项目依赖
cd aria2_downloader
pip3 install -r requirements.txt
```

#### Fedora/RHEL/CentOS
```bash
# 安装 Python 3 和 pip
sudo dnf install python3 python3-pip

# 安装 aria2c
sudo dnf install aria2

# 安装项目依赖
cd aria2_downloader
pip3 install -r requirements.txt
```

#### Arch Linux
```bash
# 安装 Python 和 aria2c
sudo pacman -S python python-pip aria2

# 安装项目依赖
cd aria2_downloader
pip install -r requirements.txt
```

## 配置 aria2c

### 基本配置
aria2_downloader 会自动管理 aria2c 进程，但您也可以手动配置：

1. **配置文件位置**: `config/aria2.conf`
2. **会话文件位置**: `runtime/aria2.session`
3. **日志文件位置**: `runtime/aria2.log`

### 常用配置选项
```conf
# 下载目录
dir=~/Downloads

# 最大并发下载数
max-concurrent-downloads=5

# 连接数限制
max-connection-per-server=16
split=16

# 速度限制（0 表示无限制）
max-overall-download-limit=0
max-overall-upload-limit=0

# 启用 RPC 服务
enable-rpc=true
rpc-listen-all=true
rpc-allow-origin-all=true
rpc-secret=your_secret_token

# 断点续传
continue=true
```

### 自定义配置
您可以编辑 `config/aria2.conf` 文件来自定义 aria2c 设置。应用程序启动时会自动使用此配置文件。

## 运行应用程序

### 图形界面模式（默认）
```bash
python src/main.py
```

### 命令行模式
```bash
# 显示帮助信息
python src/main.py --help

# 使用命令行模式（无 GUI）
python src/main.py --no-gui --url "https://example.com/file.zip"

# 指定配置文件
python src/main.py --config custom_config.yaml

# 设置日志级别
python src/main.py --log-level DEBUG
```

### 常用命令行参数
| 参数 | 说明 | 示例 |
|------|------|------|
| `--config` | 指定配置文件路径 | `--config my_config.yaml` |
| `--log-level` | 设置日志级别 | `--log-level DEBUG` |
| `--no-gui` | 使用命令行模式 | `--no-gui` |
| `--url` | 直接添加下载链接 | `--url "http://example.com/file.zip"` |
| `--output-dir` | 设置下载目录 | `--output-dir ~/Downloads` |
| `--max-concurrent` | 最大并发任务数 | `--max-concurrent 3` |

## 故障排除

### 常见问题

#### 1. "aria2c not found" 错误
**问题**: 应用程序找不到 aria2c 可执行文件
**解决方案**:
- 确保 aria2c 已正确安装
- 验证 aria2c 是否在系统 PATH 中
- Windows: 在命令提示符中运行 `aria2c --version`
- Linux/macOS: 在终端中运行 `which aria2c`

#### 2. "Failed to connect to aria2 RPC" 错误
**问题**: 无法连接到 aria2c RPC 服务
**解决方案**:
1. 检查 aria2c 进程是否正在运行
2. 验证 RPC 配置是否正确
3. 检查防火墙设置是否阻止了本地连接
4. 尝试重启应用程序

#### 3. Python 依赖安装失败
**问题**: `pip install` 失败
**解决方案**:
```bash
# 升级 pip
python -m pip install --upgrade pip

# 使用国内镜像源（中国用户）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或使用阿里云镜像
pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
```

#### 4. PyQt5 安装问题
**问题**: 无法安装 PyQt5
**解决方案**:
```bash
# 使用 pip 安装
pip install PyQt5

# 如果遇到权限问题，使用用户安装
pip install --user PyQt5

# 或者使用系统包管理器
# Ubuntu/Debian: sudo apt install python3-pyqt5
# Fedora: sudo dnf install python3-qt5
# macOS: brew install pyqt5
```

### 日志文件
应用程序会生成日志文件，位置取决于配置：
- Windows: `%APPDATA%\aria2_downloader\logs\`
- Linux/macOS: `~/.config/aria2_downloader/logs/`

查看日志可以帮助诊断问题：
```bash
# 查看最新日志
tail -f ~/.config/aria2_downloader/logs/app.log
```

## 高级配置

### 使用虚拟环境
推荐使用虚拟环境来隔离项目依赖：

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行程序
python src/main.py

# 退出虚拟环境
deactivate
```

### 系统服务配置（Linux/macOS）
您可以将 aria2_downloader 配置为系统服务：

1. 创建服务文件 `/etc/systemd/system/aria2-downloader.service`:
```ini
[Unit]
Description=aria2 Download Manager
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/aria2_downloader
ExecStart=/usr/bin/python3 src/main.py --no-gui
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

2. 启用并启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable aria2-downloader
sudo systemctl start aria2-downloader
```

### 代理配置
如果您的网络需要代理，可以在配置文件中设置：

```yaml
# config/default_config.yaml
network:
  proxy:
    enabled: true
    http: "http://proxy.example.com:8080"
    https: "http://proxy.example.com:8080"
    ftp: "http://proxy.example.com:8080"
```

### 多语言支持
应用程序支持多语言界面。语言文件位于 `resources/translations/` 目录。

要切换语言：
1. 打开设置对话框
2. 选择"界面"选项卡
3. 从下拉菜单中选择语言
4. 重启应用程序使更改生效

## 下一步

安装完成后，您可以：
1. 查看 [USER_GUIDE.md](USER_GUIDE.md) 了解如何使用应用程序
2. 查看 [DEVELOPMENT.md](DEVELOPMENT.md) 了解开发相关信息
3. 查看 [README.md](README.md) 获取项目概述

如有问题，请查看 [FAQ.md](FAQ.md) 或提交 Issue。