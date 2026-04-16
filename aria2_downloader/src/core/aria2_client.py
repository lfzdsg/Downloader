"""
aria2c RPC 客户端模块
提供与 aria2c 进程的 JSON-RPC 通信功能
"""

import json
import logging
import time
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urljoin

import requests
from requests.exceptions import RequestException, ConnectionError, Timeout

logger = logging.getLogger(__name__)


class Aria2Client:
    """aria2c RPC 客户端"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6800,
        secret: Optional[str] = None,
        timeout: int = 30,
    ):
        """
        初始化 aria2c 客户端

        Args:
            host: aria2c RPC 服务器主机
            port: aria2c RPC 服务器端口
            secret: RPC 密钥（如果有）
            timeout: 请求超时时间（秒）
        """
        self.host = host
        self.port = port
        self.secret = secret
        self.timeout = timeout
        self.rpc_url = f"http://{host}:{port}/jsonrpc"
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self._connected = False

    def connect(self) -> bool:
        """
        连接到 aria2c RPC 服务器

        Returns:
            bool: 连接是否成功
        """
        try:
            # 测试连接
            response = self._call_rpc("aria2.getVersion")
            if response and "version" in response:
                self._connected = True
                logger.info(
                    f"成功连接到 aria2c (版本: {response['version']}, 主机: {self.host}:{self.port})"
                )
                return True
        except Exception as e:
            logger.error(f"连接到 aria2c 失败: {e}")
            self._connected = False
        return False

    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._connected

    def _call_rpc(
        self, method: str, params: Optional[List[Any]] = None, id_: str = "1"
    ) -> Optional[Dict]:
        """
        调用 aria2c RPC 方法

        Args:
            method: RPC 方法名
            params: 方法参数
            id_: 请求 ID

        Returns:
            Optional[Dict]: 响应数据，失败时返回 None
        """
        if params is None:
            params = []

        # 如果有密钥，添加到参数开头
        if self.secret:
            params = [f"token:{self.secret}"] + params

        payload = {
            "jsonrpc": "2.0",
            "id": id_,
            "method": method,
            "params": params,
        }

        try:
            logger.debug(f"调用 RPC 方法: {method}, 参数: {params}")
            response = self.session.post(
                self.rpc_url, data=json.dumps(payload), timeout=self.timeout
            )
            response.raise_for_status()

            result = response.json()
            if "error" in result and result["error"]:
                error_msg = result["error"].get("message", "Unknown error")
                logger.error(f"RPC 错误: {error_msg} (方法: {method})")
                return None

            return result.get("result")

        except ConnectionError:
            logger.error(f"无法连接到 aria2c RPC 服务器: {self.rpc_url}")
            self._connected = False
        except Timeout:
            logger.error(f"请求超时: {self.rpc_url}")
        except RequestException as e:
            logger.error(f"网络请求错误: {e}")
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析错误: {e}")
        except Exception as e:
            logger.error(f"未知错误: {e}")

        return None

    # ==================== 下载任务管理 ====================

    def add_uri(
        self, uris: Union[str, List[str]], options: Optional[Dict] = None
    ) -> Optional[str]:
        """
        添加下载任务

        Args:
            uris: 下载链接（单个字符串或字符串列表）
            options: 下载选项

        Returns:
            Optional[str]: 任务 GID，失败时返回 None
        """
        if isinstance(uris, str):
            uris = [uris]

        if options is None:
            options = {}

        params = [uris, options]
        result = self._call_rpc("aria2.addUri", params)
        return result if result else None

    def add_torrent(
        self, torrent_file: str, options: Optional[Dict] = None
    ) -> Optional[str]:
        """
        添加种子文件下载任务

        Args:
            torrent_file: 种子文件路径或 base64 编码的内容
            options: 下载选项

        Returns:
            Optional[str]: 任务 GID，失败时返回 None
        """
        if options is None:
            options = {}

        params = [torrent_file, [], options]
        result = self._call_rpc("aria2.addTorrent", params)
        return result if result else None

    def add_metalink(
        self, metalink_file: str, options: Optional[Dict] = None
    ) -> Optional[List[str]]:
        """
        添加 Metalink 文件下载任务

        Args:
            metalink_file: Metalink 文件路径或 base64 编码的内容
            options: 下载选项

        Returns:
            Optional[List[str]]: 任务 GID 列表，失败时返回 None
        """
        if options is None:
            options = {}

        params = [metalink_file, options]
        result = self._call_rpc("aria2.addMetalink", params)
        return result if result else None

    # ==================== 任务控制 ====================

    def pause(self, gid: str) -> bool:
        """
        暂停下载任务

        Args:
            gid: 任务 GID

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.pause", [gid])
        return result == gid

    def unpause(self, gid: str) -> bool:
        """
        继续下载任务

        Args:
            gid: 任务 GID

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.unpause", [gid])
        return result == gid

    def remove(self, gid: str) -> bool:
        """
        移除下载任务

        Args:
            gid: 任务 GID

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.remove", [gid])
        return result == gid

    def force_remove(self, gid: str) -> bool:
        """
        强制移除下载任务（即使正在下载）

        Args:
            gid: 任务 GID

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.forceRemove", [gid])
        return result == gid

    def get_status(self, gid: str) -> Optional[Dict]:
        """
        获取任务状态
        
        Args:
            gid: 任务 GID
            
        Returns:
            Optional[Dict]: 任务状态信息，失败时返回 None
        """
        result = self._call_rpc("aria2.tellStatus", [gid])
        return result
    
    def pause_all(self) -> bool:
        """
        暂停所有下载任务

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.pauseAll")
        return result == "OK"

    def unpause_all(self) -> bool:
        """
        继续所有下载任务

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.unpauseAll")
        return result == "OK"

    # ==================== 任务状态查询 ====================

    def tell_status(
        self, gid: str, keys: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """
        获取任务状态

        Args:
            gid: 任务 GID
            keys: 要获取的字段列表，None 表示获取所有字段

        Returns:
            Optional[Dict]: 任务状态信息
        """
        if keys is None:
            keys = []

        params = [gid, keys]
        return self._call_rpc("aria2.tellStatus", params)

    def get_active_downloads(self) -> List[str]:
        """
        获取活动下载任务的 GID 列表

        Returns:
            List[str]: 活动任务的 GID 列表
        """
        result = self._call_rpc("aria2.tellActive")
        return [task["gid"] for task in result] if result else []

    def get_waiting_downloads(self, offset: int = 0, num: int = 1000) -> List[str]:
        """
        获取等待下载任务的 GID 列表

        Args:
            offset: 起始偏移
            num: 获取数量

        Returns:
            List[str]: 等待任务的 GID 列表
        """
        result = self._call_rpc("aria2.tellWaiting", [offset, num])
        return [task["gid"] for task in result] if result else []

    def get_stopped_downloads(self, offset: int = 0, num: int = 1000) -> List[str]:
        """
        获取已停止下载任务的 GID 列表

        Args:
            offset: 起始偏移
            num: 获取数量

        Returns:
            List[str]: 已停止任务的 GID 列表
        """
        result = self._call_rpc("aria2.tellStopped", [offset, num])
        return [task["gid"] for task in result] if result else []

    def get_all_downloads(self) -> List[Dict]:
        """
        获取所有下载任务（活动、等待、已停止）

        Returns:
            List[Dict]: 所有任务信息
        """
        all_tasks = []

        # 获取活动任务
        active = self._call_rpc("aria2.tellActive")
        if active:
            all_tasks.extend(active)

        # 获取等待任务
        waiting = self._call_rpc("aria2.tellWaiting", [0, 1000])
        if waiting:
            all_tasks.extend(waiting)

        # 获取已停止任务
        stopped = self._call_rpc("aria2.tellStopped", [0, 1000])
        if stopped:
            all_tasks.extend(stopped)

        return all_tasks

    # ==================== 全局状态查询 ====================

    def get_global_stat(self) -> Optional[Dict]:
        """
        获取全局统计信息

        Returns:
            Optional[Dict]: 全局统计信息
        """
        return self._call_rpc("aria2.getGlobalStat")

    def get_version(self) -> Optional[Dict]:
        """
        获取 aria2c 版本信息

        Returns:
            Optional[Dict]: 版本信息
        """
        return self._call_rpc("aria2.getVersion")

    def get_session_info(self) -> Optional[Dict]:
        """
        获取会话信息

        Returns:
            Optional[Dict]: 会话信息
        """
        return self._call_rpc("aria2.getSessionInfo")

    # ==================== 配置管理 ====================

    def get_options(self, gid: str) -> Optional[Dict]:
        """
        获取任务选项

        Args:
            gid: 任务 GID

        Returns:
            Optional[Dict]: 任务选项
        """
        return self._call_rpc("aria2.getOption", [gid])

    def change_options(self, gid: str, options: Dict) -> bool:
        """
        修改任务选项

        Args:
            gid: 任务 GID
            options: 新的选项

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.changeOption", [gid, options])
        return result == "OK"

    def get_global_options(self) -> Optional[Dict]:
        """
        获取全局选项

        Returns:
            Optional[Dict]: 全局选项
        """
        return self._call_rpc("aria2.getGlobalOption")

    def change_global_options(self, options: Dict) -> bool:
        """
        修改全局选项

        Args:
            options: 新的全局选项

        Returns:
            bool: 操作是否成功
        """
        result = self._call_rpc("aria2.changeGlobalOption", [options])
        return result == "OK"

    # ==================== 实用方法 ====================

    def get_download_speed(self) -> float:
        """
        获取总下载速度（字节/秒）

        Returns:
            float: 下载速度（字节/秒）
        """
        stat = self.get_global_stat()
        if stat and "downloadSpeed" in stat:
            return float(stat["downloadSpeed"])
        return 0.0

    def get_upload_speed(self) -> float:
        """
        获取总上传速度（字节/秒）

        Returns:
            float: 上传速度（字节/秒）
        """
        stat = self.get_global_stat()
        if stat and "uploadSpeed" in stat:
            return float(stat["uploadSpeed"])
        return 0.0

    def get_task_progress(self, gid: str) -> Optional[float]:
        """
        获取任务进度（0-100）

        Args:
            gid: 任务 GID

        Returns:
            Optional[float]: 进度百分比，失败时返回 None
        """
        status = self.tell_status(gid, ["completedLength", "totalLength"])
        if not status:
            return None

        completed = float(status.get("completedLength", 0))
        total = float(status.get("totalLength", 0))

        if total <= 0:
            return 0.0

        return (completed / total) * 100

    def get_task_speed(self, gid: str) -> Optional[float]:
        """
        获取任务下载速度（字节/秒）

        Args:
            gid: 任务 GID

        Returns:
            Optional[float]: 下载速度，失败时返回 None
        """
        status = self.tell_status(gid, ["downloadSpeed"])
        if not status or "downloadSpeed" not in status:
            return None

        return float(status["downloadSpeed"])

    def close(self):
        """关闭客户端连接"""
        self.session.close()
        self._connected = False
        logger.info("aria2c 客户端已关闭")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()


# 工具函数
def format_speed(speed_bytes: float) -> str:
    """
    格式化速度显示

    Args:
        speed_bytes: 速度（字节/秒）

    Returns:
        str: 格式化后的速度字符串
    """
    if speed_bytes >= 1024 * 1024:  # MB/s
        return f"{speed_bytes / (1024 * 1024):.2f} MB/s"
    elif speed_bytes >= 1024:  # KB/s
        return f"{speed_bytes / 1024:.2f} KB/s"
    else:  # B/s
        return f"{speed_bytes:.0f} B/s"


def format_size(size_bytes: float) -> str:
    """
    格式化文件大小

    Args:
        size_bytes: 文件大小（字节）

    Returns:
        str: 格式化后的大小字符串
    """
    if size_bytes >= 1024 * 1024 * 1024:  # GB
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
    elif size_bytes >= 1024 * 1024:  # MB
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    elif size_bytes >= 1024:  # KB
        return f"{size_bytes / 1024:.2f} KB"
    else:  # B
        return f"{size_bytes:.0f} B"


if __name__ == "__main__":
    # 测试代码
    import sys

    logging.basicConfig(level=logging.INFO)

    client = Aria2Client()
    if client.connect():
        print("✅ 成功连接到 aria2c")
        version = client.get_version()
        if version:
            print(f"aria2c 版本: {version.get('version')}")

        stat = client.get_global_stat()
        if stat:
            print(f"下载速度: {format_speed(float(stat.get('downloadSpeed', 0)))}")
            print(f"上传速度: {format_speed(float(stat.get('uploadSpeed', 0)))}")

        active = client.get_active_downloads()
        print(f"活动任务数: {len(active)}")

        client.close()
    else:
        print("❌ 连接失败")
        sys.exit(1)