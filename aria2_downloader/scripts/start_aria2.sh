#!/bin/bash

# 启动 aria2c RPC 服务器脚本
# 适用于 Linux/macOS 系统

set -e

echo "=== 启动 aria2c RPC 服务器 ==="
echo ""

# 检查 aria2c 是否安装
if ! command -v aria2c &> /dev/null; then
    echo "错误: aria2c 未找到，请先安装 aria2c"
    echo "安装方法:"
    echo "  Ubuntu/Debian: sudo apt-get install aria2"
    echo "  macOS: brew install aria2"
    echo "  Windows: 从 https://github.com/aria2/aria2/releases 下载"
    exit 1
fi

# 检查配置文件
CONFIG_DIR="$HOME/.config/aria2_downloader"
CONFIG_FILE="$CONFIG_DIR/aria2.conf"

if [ ! -f "$CONFIG_FILE" ]; then
    echo "配置文件不存在: $CONFIG_FILE"
    echo "正在创建默认配置..."
    mkdir -p "$CONFIG_DIR"
    
    # 创建默认配置文件
    cat > "$CONFIG_FILE" << EOF
# aria2c 配置文件
dir=$HOME/Downloads
continue=true
max-concurrent-downloads=5
max-connection-per-server=16
split=5
min-split-size=20M
enable-rpc=true
rpc-listen-all=true
rpc-listen-port=6800
rpc-allow-origin-all=true
EOF
    
    echo "已创建默认配置文件: $CONFIG_FILE"
fi

# 检查 aria2c 是否已经在运行
if pgrep -x "aria2c" > /dev/null; then
    echo "aria2c 已经在运行 (PID: $(pgrep -x "aria2c"))"
    echo "如果要重启，请先停止现有进程:"
    echo "  pkill aria2c"
    echo ""
    read -p "是否要停止并重启 aria2c? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "停止 aria2c..."
        pkill aria2c || true
        sleep 2
    else
        echo "使用现有 aria2c 进程"
        exit 0
    fi
fi

# 启动 aria2c
echo "启动 aria2c..."
echo "配置文件: $CONFIG_FILE"
echo "RPC 端口: 6800"
echo ""

# 在后台启动 aria2c
aria2c --conf-path="$CONFIG_FILE" --daemon=true

# 检查是否启动成功
sleep 2
if pgrep -x "aria2c" > /dev/null; then
    PID=$(pgrep -x "aria2c")
    echo "✅ aria2c 启动成功 (PID: $PID)"
    echo ""
    echo "RPC 服务器信息:"
    echo "  地址: http://localhost:6800/jsonrpc"
    echo "  端口: 6800"
    echo ""
    echo "可以使用以下命令测试连接:"
    echo "  curl http://localhost:6800/jsonrpc -X POST -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"aria2.getVersion\"}'"
    echo ""
    echo "停止 aria2c:"
    echo "  pkill aria2c"
    echo "  或使用脚本: scripts/stop_aria2.sh"
else
    echo "❌ aria2c 启动失败"
    echo "请检查配置文件: $CONFIG_FILE"
    echo "手动启动命令:"
    echo "  aria2c --conf-path=\"$CONFIG_FILE\""
    exit 1
fi

# 创建停止脚本
cat > "$(dirname "$0")/stop_aria2.sh" << EOF
#!/bin/bash
# 停止 aria2c 服务器

echo "停止 aria2c..."
if pgrep -x "aria2c" > /dev/null; then
    pkill aria2c
    echo "aria2c 已停止"
else
    echo "aria2c 未在运行"
fi
EOF

chmod +x "$(dirname "$0")/stop_aria2.sh"

echo "停止脚本已创建: scripts/stop_aria2.sh"