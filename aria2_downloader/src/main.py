#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
aria2_downloader 主程序入口
基于 PyQt5 和 aria2c 的桌面下载管理器
"""

import sys
import os
import argparse
import logging
from dataclasses import dataclass
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.logger import setup_logger, get_logger
from src.core.config_manager import ConfigManager
from src.gui.main_window import MainWindow
from src.gui.resources import Resources

# 应用程序信息
APP_NAME = "aria2_downloader"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "基于 PyQt5 和 aria2c 的桌面下载管理器"


@dataclass
class Aria2ServiceHandle:
    """Tracks whether this application owns the aria2c process."""

    pid: int
    owned_by_app: bool
    rpc_port: int
    rpc_secret: str = ""


def safe_print(message: str = ""):
    """Print text safely on Windows consoles with legacy encodings."""
    try:
        print(message)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "utf-8"
        print(message.encode(encoding, errors="replace").decode(encoding))


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description=APP_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"{APP_NAME} {APP_VERSION}",
        help="显示版本信息"
    )
    
    parser.add_argument(
        "-c", "--config",
        type=str,
        help="指定配置文件路径"
    )
    
    parser.add_argument(
        "-l", "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="设置日志级别（默认: INFO）"
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        help="指定日志文件路径"
    )
    
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="不启动 GUI，仅运行后台服务"
    )
    
    parser.add_argument(
        "--no-aria2",
        action="store_true",
        help="不自动启动 aria2c 服务"
    )
    
    parser.add_argument(
        "--aria2-config",
        type=str,
        help="指定 aria2c 配置文件路径"
    )
    
    return parser.parse_args()


def check_dependencies():
    """检查依赖"""
    missing_deps = []
    
    # 检查 Python 版本
    if sys.version_info < (3, 8):
        missing_deps.append("Python 3.8 或更高版本")
    
    # 检查 PyQt5
    try:
        from PyQt5 import QtWidgets
    except ImportError:
        missing_deps.append("PyQt5 (使用 pip install PyQt5 安装)")
    
    # 检查其他依赖
    try:
        import requests
    except ImportError:
        missing_deps.append("requests (使用 pip install requests 安装)")
    
    try:
        import yaml
    except ImportError:
        missing_deps.append("PyYAML (使用 pip install PyYAML 安装)")
    
    try:
        import psutil
    except ImportError:
        missing_deps.append("psutil (使用 pip install psutil 安装)")
    
    if missing_deps:
        print("缺少以下依赖:")
        for dep in missing_deps:
            print(f"  - {dep}")
        print("\n请使用以下命令安装:")
        print("  pip install -r requirements.txt")
        return False
    
    return True


def check_aria2c():
    """检查 aria2c 是否可用"""
    import subprocess
    import shutil
    
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    local_aria2c = os.path.join(project_dir, "aria2c.exe")

    # 优先检查项目目录中的 aria2c.exe，再检查 PATH。
    aria2c_path = local_aria2c if os.path.exists(local_aria2c) else shutil.which("aria2c")
    
    if aria2c_path:
        try:
            # 获取版本信息
            result = subprocess.run(
                [aria2c_path, "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                safe_print(f"[OK] aria2c 可用: {version_line}")
                return True
        except Exception:
            pass
    
    safe_print("[WARN] aria2c 未找到或不可用")
    safe_print("请安装 aria2c:")
    safe_print("  - Windows: 从 https://github.com/aria2/aria2/releases 下载")
    safe_print("  - macOS: brew install aria2")
    safe_print("  - Linux: sudo apt-get install aria2 或 sudo yum install aria2")
    safe_print("\n或者将 aria2c.exe 放到项目根目录，或添加到 PATH 环境变量")
    return False


def wait_for_aria2c_rpc(port: int, secret: str = "", timeout: float = 5.0) -> bool:
    """Wait until the aria2c JSON-RPC endpoint is reachable."""
    import json
    import time
    import requests

    rpc_url = f"http://localhost:{port}/jsonrpc"
    deadline = time.time() + timeout
    params = [f"token:{secret}"] if secret else []
    payload = {
        "jsonrpc": "2.0",
        "id": "startup-check",
        "method": "aria2.getVersion",
        "params": params,
    }

    while time.time() < deadline:
        try:
            response = requests.post(rpc_url, data=json.dumps(payload), timeout=1)
            response.raise_for_status()
            result = response.json()
            if result.get("result", {}).get("version"):
                return True
        except Exception:
            time.sleep(0.2)

    return False


def start_aria2c_service(config_manager: ConfigManager, aria2_config: str = None):
    """启动 aria2c 服务"""
    import subprocess
    import shutil
    import os
    
    logger = get_logger()
    
    # 优先使用项目目录中的 aria2c.exe
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    local_aria2c = os.path.join(project_dir, "aria2c.exe")
    
    aria2c_path = None
    
    # 1. 检查项目目录中的 aria2c.exe
    if os.path.exists(local_aria2c):
        aria2c_path = local_aria2c
        logger.info(f"使用项目目录中的 aria2c.exe: {aria2c_path}")
    else:
        # 2. 检查系统 PATH 中的 aria2c
        aria2c_path = shutil.which("aria2c")
        if aria2c_path:
            logger.info(f"使用系统 PATH 中的 aria2c: {aria2c_path}")
    
    if not aria2c_path:
        logger.error("aria2c 未找到，无法启动服务")
        logger.error("请将 aria2c.exe 放在项目目录中或添加到系统 PATH")
        return None
    
    # 获取 aria2c 配置
    if aria2_config:
        config_file = aria2_config
    else:
        config_file = str(config_manager.get_config_dir_path() / "aria2.conf")

        # Use the project-local aria2.conf by default. Generate it only when
        # missing, so hand-edited local configuration is respected.
        if not os.path.exists(config_file) and not config_manager.save_aria2_config(config_file):
            logger.error(f"aria2c 配置文件生成失败: {config_file}")
            return None
    
    rpc_port = config_manager.get('advanced.rpc_port', 6800)
    rpc_secret = config_manager.get("advanced.rpc_secret") or ""

    # If the configured RPC endpoint is already available, use it but do not
    # claim ownership. This avoids shutting down a user's existing aria2c.
    if wait_for_aria2c_rpc(rpc_port, rpc_secret, timeout=1):
        logger.info(f"aria2c RPC already available on port {rpc_port}; reusing external service")
        return Aria2ServiceHandle(pid=0, owned_by_app=False, rpc_port=rpc_port, rpc_secret=rpc_secret)
    
    # 启动 aria2c
    try:
        cmd = [
            aria2c_path,
            "--conf-path", config_file,
            "--enable-rpc=true",
            "--rpc-listen-all=true",
            f"--rpc-listen-port={rpc_port}",
        ]
        
        # 添加 RPC 密钥（如果有）
        if rpc_secret:
            cmd.append(f"--rpc-secret={rpc_secret}")
        
        logger.info(f"启动 aria2c: {' '.join(cmd)}")
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            cwd=project_dir,
        )
        
        if wait_for_aria2c_rpc(rpc_port, rpc_secret, timeout=5):
            logger.info(f"aria2c started successfully (PID: {process.pid})")
            return Aria2ServiceHandle(
                pid=process.pid,
                owned_by_app=True,
                rpc_port=rpc_port,
                rpc_secret=rpc_secret,
            )

        if process.poll() is None:
            process.terminate()
            logger.error("aria2c RPC 服务启动超时")
            return None

        stderr = process.stderr.read()
        if process.returncode == 0:
            logger.error("aria2c 进程已退出，但 RPC 服务不可用")
        else:
            logger.error(f"aria2c 启动失败: {stderr}")
        return None
            
    except Exception as e:
        logger.error(f"启动 aria2c 失败: {e}")
        return None


def stop_aria2c_service(handle: Aria2ServiceHandle):
    """Stop only the aria2c instance started by this application."""
    import json
    import time
    import psutil
    import requests

    logger = get_logger()

    if not handle or not handle.owned_by_app:
        logger.info("aria2c was not started by this app; leaving it running")
        return False

    stopped = False
    params = [f"token:{handle.rpc_secret}"] if handle.rpc_secret else []
    payload = {
        "jsonrpc": "2.0",
        "id": "shutdown",
        "method": "aria2.shutdown",
        "params": params,
    }

    try:
        requests.post(
            f"http://localhost:{handle.rpc_port}/jsonrpc",
            data=json.dumps(payload),
            timeout=2,
        )
        stopped = True
        logger.info(f"Requested aria2c shutdown via RPC (PID: {handle.pid})")
    except Exception as e:
        logger.warning(f"aria2c RPC shutdown failed, trying process termination: {e}")

    if handle.pid:
        try:
            proc = psutil.Process(handle.pid)
            if proc.is_running():
                try:
                    proc.wait(timeout=3)
                except psutil.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=3)
                stopped = True
        except psutil.NoSuchProcess:
            stopped = True
        except Exception as e:
            logger.error(f"Failed to stop owned aria2c process (PID: {handle.pid}): {e}")

    # Give aria2c a moment to flush its session file after RPC shutdown.
    time.sleep(0.2)
    return stopped

def run_gui_application(config_manager: ConfigManager):
    """运行 GUI 应用程序"""
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QCoreApplication
    
    logger = get_logger()
    
    try:
        # 创建 Qt 应用程序
        app = QApplication(sys.argv)
        QCoreApplication.setApplicationName(APP_NAME)
        QCoreApplication.setApplicationVersion(APP_VERSION)
        QCoreApplication.setOrganizationName("aria2_downloader")
        
        # 设置应用程序样式
        app.setStyle("Fusion")
        
        # 创建主窗口
        logger.info("创建主窗口...")
        window = MainWindow(config_manager)
        
        # 显示窗口
        window.show()
        
        logger.info("应用程序启动成功")
        
        # 运行应用程序
        return app.exec_()
        
    except Exception as e:
        logger.error(f"GUI 应用程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


def run_cli_application(config_manager: ConfigManager):
    """运行命令行应用程序"""
    logger = get_logger()
    
    logger.info("命令行模式启动")
    logger.info("按 Ctrl+C 退出")
    
    try:
        # 这里可以添加命令行模式的功能
        # 例如：添加下载任务、查看任务状态等
        
        import time
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("接收到中断信号，退出...")
        return 0
    except Exception as e:
        logger.error(f"命令行模式运行失败: {e}")
        return 1


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()
    
    # 设置日志
    logger = setup_logger(
        name=APP_NAME,
        level=args.log_level,
        log_file=args.log_file,
        console=True,
    )
    
    logger.info(f"启动 {APP_NAME} v{APP_VERSION}")
    
    # 检查依赖
    if not check_dependencies():
        return 1
    
    # 检查 aria2c
    if not args.no_aria2 and not check_aria2c():
        logger.warning("aria2c 未找到，部分功能可能不可用")
    
    # 创建配置管理器
    try:
        config_manager = ConfigManager(config_file=args.config)
        logger.info(f"配置文件: {config_manager.get_config_file_path()}")
    except Exception as e:
        logger.error(f"加载配置失败: {e}")
        return 1
    
    # 启动 aria2c 服务（默认自动启动，除非指定 --no-aria2）
    aria2_handle = None
    if not args.no_aria2:
        logger.info("自动启动 aria2c 服务...")
        aria2_pid = start_aria2c_service(config_manager, args.aria2_config)
        if aria2_pid:
            logger.info(f"aria2c 服务已启动 (PID: {aria2_pid})")
        else:
            logger.warning("aria2c 服务启动失败，继续运行...")
    else:
        logger.info("已禁用 aria2c 自动启动")
    
    # 运行应用程序
    exit_code = 0
    try:
        if args.no_gui:
            exit_code = run_cli_application(config_manager)
        else:
            exit_code = run_gui_application(config_manager)
    except Exception as e:
        logger.error(f"应用程序运行失败: {e}")
        import traceback
        traceback.print_exc()
        exit_code = 1
    finally:
        # 清理资源
        if aria2_pid:
            logger.info("停止 aria2c 服务...")
            stop_aria2c_service()
        
        logger.info("应用程序退出")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
