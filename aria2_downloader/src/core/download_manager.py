"""
下载管理器模块
协调下载任务的生命周期和管理
"""

import logging
import threading
import time
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from queue import Queue, Empty

from .aria2_client import Aria2Client
from .task_queue import TaskPriority, TaskQueue
from .config_manager import ConfigManager

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """下载任务状态"""
    WAITING = "waiting"      # 等待中
    ACTIVE = "active"        # 下载中
    PAUSED = "paused"       # 已暂停
    COMPLETED = "completed" # 已完成
    ERROR = "error"         # 错误
    REMOVED = "removed"     # 已移除


@dataclass
class DownloadTask:
    """下载任务数据类"""
    id: str                  # 任务ID（本地）
    gid: Optional[str] = None  # aria2c GID
    url: str = ""           # 下载URL
    filename: str = ""      # 文件名
    directory: str = ""     # 下载目录
    status: TaskStatus = TaskStatus.WAITING
    progress: float = 0.0   # 进度百分比
    speed: float = 0.0      # 下载速度（字节/秒）
    size: int = 0           # 文件大小（字节）
    downloaded: int = 0     # 已下载大小（字节）
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    error_message: str = ""
    options: Dict[str, Any] = field(default_factory=dict)


class DownloadManager:
    """下载管理器"""

    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        初始化下载管理器

        Args:
            config_manager: 配置管理器实例
        """
        self.config_manager = config_manager or ConfigManager()
        self.aria2_client = Aria2Client()
        self.task_queue = TaskQueue()
        
        # 任务存储
        self.tasks: Dict[str, DownloadTask] = {}
        self.gid_to_task_id: Dict[str, str] = {}
        
        # 线程控制
        self._running = False
        self._update_thread: Optional[threading.Thread] = None
        self._update_interval = 1.0  # 状态更新间隔（秒）
        
        # 回调函数
        self._callbacks: Dict[str, List[Callable]] = {
            "task_added": [],
            "task_updated": [],
            "task_completed": [],
            "task_error": [],
            "task_removed": [],
            "status_updated": [],
        }
        
        # 事件队列
        self._event_queue = Queue()
        
        logger.info("下载管理器初始化完成")

    def start(self) -> bool:
        """
        启动下载管理器

        Returns:
            bool: 启动是否成功
        """
        if self._running:
            logger.warning("下载管理器已经在运行")
            return True

        # 连接到 aria2c
        if not self.aria2_client.connect():
            logger.error("无法连接到 aria2c，下载管理器启动失败")
            return False

        # 启动状态更新线程
        self._running = True
        self._update_thread = threading.Thread(
            target=self._update_loop, daemon=True, name="DownloadManager-Update"
        )
        self._update_thread.start()
        
        # 启动事件处理线程
        event_thread = threading.Thread(
            target=self._event_loop, daemon=True, name="DownloadManager-Event"
        )
        event_thread.start()
        
        logger.info("下载管理器已启动")
        return True

    def stop(self):
        """停止下载管理器"""
        self._running = False
        
        if self._update_thread:
            self._update_thread.join(timeout=5.0)
        
        self.aria2_client.close()
        logger.info("下载管理器已停止")

    def add_task(
        self,
        url: str,
        filename: str = "",
        directory: str = "",
        options: Optional[Dict] = None,
    ) -> Optional[str]:
        """
        添加下载任务

        Args:
            url: 下载URL
            filename: 文件名（可选）
            directory: 下载目录（可选）
            options: 下载选项（可选）

        Returns:
            Optional[str]: 任务ID，失败时返回None
        """
        if not url:
            logger.error("URL不能为空")
            return None

        # 生成任务ID
        task_id = f"task_{int(time.time() * 1000)}_{len(self.tasks)}"
        
        # 创建任务对象
        task = DownloadTask(
            id=task_id,
            url=url,
            filename=filename,
            directory=directory or self.config_manager.get("download.directory", "~/Downloads"),
            status=TaskStatus.WAITING,
            options=options or {},
        )
        
        # 添加到任务列表
        self.tasks[task_id] = task
        
        # 添加到队列
        self.task_queue.add_task(task_id, priority=TaskPriority.NORMAL)
        
        # 触发回调
        self._emit_event("task_added", task)
        
        logger.info(f"添加下载任务: {task_id} - {url}")
        return task_id

    def add_tasks(self, urls: List[str], **kwargs) -> List[str]:
        """
        批量添加下载任务

        Args:
            urls: URL列表
            **kwargs: 其他参数（同add_task）

        Returns:
            List[str]: 成功添加的任务ID列表
        """
        task_ids = []
        for url in urls:
            task_id = self.add_task(url, **kwargs)
            if task_id:
                task_ids.append(task_id)
        
        return task_ids

    def pause_task(self, task_id: str) -> bool:
        """
        暂停下载任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 操作是否成功
        """
        task = self.tasks.get(task_id)
        if not task:
            logger.error(f"任务不存在: {task_id}")
            return False

        if task.status not in [TaskStatus.ACTIVE, TaskStatus.WAITING]:
            logger.warning(f"任务状态不允许暂停: {task_id} - {task.status}")
            return False

        if task.gid:
            # 暂停 aria2c 中的任务
            success = self.aria2_client.pause(task.gid)
            if not success:
                logger.error(f"暂停 aria2c 任务失败: {task.gid}")
                return False
        
        # 更新任务状态
        task.status = TaskStatus.PAUSED
        task.updated_at = datetime.now()
        
        # 从队列中移除（如果是等待状态）
        self.task_queue.remove_task(task_id)
        
        # 触发回调
        self._emit_event("task_updated", task)
        
        logger.info(f"暂停任务: {task_id}")
        return True

    def resume_task(self, task_id: str) -> bool:
        """
        继续下载任务

        Args:
            task_id: 任务ID

        Returns:
            bool: 操作是否成功
        """
        task = self.tasks.get(task_id)
        if not task:
            logger.error(f"任务不存在: {task_id}")
            return False

        if task.status != TaskStatus.PAUSED:
            logger.warning(f"任务状态不允许继续: {task_id} - {task.status}")
            return False

        if task.gid:
            # 继续 aria2c 中的任务
            success = self.aria2_client.unpause(task.gid)
            if not success:
                logger.error(f"继续 aria2c 任务失败: {task.gid}")
                return False
            
            task.status = TaskStatus.ACTIVE
        else:
            # 重新添加到队列
            task.status = TaskStatus.WAITING
            self.task_queue.add_task(task_id, priority=TaskPriority.NORMAL)
        
        task.updated_at = datetime.now()
        
        # 触发回调
        self._emit_event("task_updated", task)
        
        logger.info(f"继续任务: {task_id}")
        return True

    def remove_task(self, task_id: str, remove_files: bool = False) -> bool:
        """
        移除下载任务

        Args:
            task_id: 任务ID
            remove_files: 是否删除已下载的文件

        Returns:
            bool: 操作是否成功
        """
        task = self.tasks.get(task_id)
        if not task:
            logger.error(f"任务不存在: {task_id}")
            return False

        if task.gid:
            # 移除 aria2c 中的任务
            if remove_files:
                success = self.aria2_client.force_remove(task.gid)
            else:
                success = self.aria2_client.remove(task.gid)
            
            if not success:
                logger.error(f"移除 aria2c 任务失败: {task.gid}")
                return False
            
            # 清理映射
            if task.gid in self.gid_to_task_id:
                del self.gid_to_task_id[task.gid]

        # 从队列中移除
        self.task_queue.remove_task(task_id)
        
        # 更新任务状态
        task.status = TaskStatus.REMOVED
        task.updated_at = datetime.now()
        
        # 触发回调
        self._emit_event("task_removed", task)
        
        # 从任务列表中移除
        del self.tasks[task_id]
        
        logger.info(f"移除任务: {task_id}")
        return True

    def get_task(self, task_id: str) -> Optional[DownloadTask]:
        """获取任务信息"""
        return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[DownloadTask]:
        """获取所有任务"""
        return list(self.tasks.values())

    def get_active_tasks(self) -> List[DownloadTask]:
        """获取活动任务"""
        return [task for task in self.tasks.values() 
                if task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]]

    def get_completed_tasks(self) -> List[DownloadTask]:
        """获取已完成任务"""
        return [task for task in self.tasks.values() 
                if task.status == TaskStatus.COMPLETED]

    def get_error_tasks(self) -> List[DownloadTask]:
        """获取错误任务"""
        return [task for task in self.tasks.values() 
                if task.status == TaskStatus.ERROR]

    def clear_completed_tasks(self):
        """清理已完成任务"""
        completed_ids = [task.id for task in self.get_completed_tasks()]
        for task_id in completed_ids:
            del self.tasks[task_id]
        
        logger.info(f"清理了 {len(completed_ids)} 个已完成任务")

    # ==================== 回调管理 ====================

    def register_callback(self, event: str, callback: Callable):
        """
        注册事件回调

        Args:
            event: 事件名称
            callback: 回调函数
        """
        if event in self._callbacks:
            self._callbacks[event].append(callback)
        else:
            logger.warning(f"未知事件: {event}")

    def unregister_callback(self, event: str, callback: Callable):
        """
        取消注册事件回调

        Args:
            event: 事件名称
            callback: 回调函数
        """
        if event in self._callbacks and callback in self._callbacks[event]:
            self._callbacks[event].remove(callback)

    def _emit_event(self, event: str, task: DownloadTask):
        """触发事件"""
        if event in self._callbacks:
            for callback in self._callbacks[event]:
                try:
                    callback(task)
                except Exception as e:
                    logger.error(f"回调函数执行错误: {e}")

    # ==================== 内部方法 ====================

    def _update_loop(self):
        """状态更新循环"""
        while self._running:
            try:
                self._update_tasks()
                self._process_queue()
                time.sleep(self._update_interval)
            except Exception as e:
                logger.error(f"状态更新循环错误: {e}")
                time.sleep(5.0)  # 出错后等待更长时间

    def _update_tasks(self):
        """更新任务状态"""
        if not self.aria2_client.is_connected():
            # 尝试重新连接
            if not self.aria2_client.connect():
                logger.warning("无法连接到 aria2c，跳过状态更新")
                return

        # 获取 aria2c 中的所有任务
        try:
            aria2_tasks = self.aria2_client.get_all_downloads()
        except Exception as e:
            logger.error(f"获取 aria2c 任务失败: {e}")
            return

        # 更新本地任务状态
        for aria2_task in aria2_tasks:
            gid = aria2_task.get("gid")
            if not gid:
                continue

            # 查找对应的本地任务
            task_id = self.gid_to_task_id.get(gid)
            if not task_id:
                # 可能是外部添加的任务，创建本地记录
                task_id = self._create_task_from_aria2(aria2_task)
                if not task_id:
                    continue

            task = self.tasks.get(task_id)
            if not task:
                continue

            # 更新任务信息
            self._update_task_from_aria2(task, aria2_task)

    def _create_task_from_aria2(self, aria2_task: Dict) -> Optional[str]:
        """从 aria2c 任务创建本地任务"""
        gid = aria2_task.get("gid")
        files = aria2_task.get("files", [])
        
        if not files:
            return None

        # 获取第一个文件的URL
        uris = files[0].get("uris", [])
        if not uris:
            return None

        url = uris[0].get("uri", "")
        if not url:
            return None

        # 创建任务
        task_id = f"aria2_{gid}"
        task = DownloadTask(
            id=task_id,
            gid=gid,
            url=url,
            status=TaskStatus.ACTIVE,
        )
        
        # 更新任务信息
        self._update_task_from_aria2(task, aria2_task)
        
        # 保存任务
        self.tasks[task_id] = task
        self.gid_to_task_id[gid] = task_id
        
        logger.info(f"从 aria2c 导入任务: {task_id} - {url}")
        return task_id

    def _update_task_from_aria2(self, task: DownloadTask, aria2_task: Dict):
        """从 aria2c 任务更新本地任务"""
        old_status = task.status
        
        # 更新基本信息
        task.gid = aria2_task.get("gid", task.gid)
        
        # 更新状态
        aria2_status = aria2_task.get("status")
        if aria2_status == "active":
            task.status = TaskStatus.ACTIVE
        elif aria2_status == "waiting":
            task.status = TaskStatus.WAITING
        elif aria2_status == "paused":
            task.status = TaskStatus.PAUSED
        elif aria2_status == "complete":
            task.status = TaskStatus.COMPLETED
        elif aria2_status == "error":
            task.status = TaskStatus.ERROR
            task.error_message = aria2_task.get("errorMessage", "")
        
        # 更新进度和大小
        task.downloaded = int(aria2_task.get("completedLength", 0))
        task.size = int(aria2_task.get("totalLength", 0))
        
        if task.size > 0:
            task.progress = (task.downloaded / task.size) * 100
        else:
            task.progress = 0.0
        
        # 更新速度
        task.speed = float(aria2_task.get("downloadSpeed", 0))
        
        # 更新文件名
        files = aria2_task.get("files", [])
        if files and "path" in files[0]:
            task.filename = files[0]["path"].split("/")[-1]
        
        task.updated_at = datetime.now()
        
        # 触发状态更新事件
        if old_status != task.status:
            if task.status == TaskStatus.COMPLETED:
                self._emit_event("task_completed", task)
            elif task.status == TaskStatus.ERROR:
                self._emit_event("task_error", task)
            else:
                self._emit_event("task_updated", task)

    def _process_queue(self):
        """处理任务队列"""
        max_concurrent = self.config_manager.get("download.max_concurrent_downloads", 5)
        
        # 获取当前活动任务数
        active_count = len([t for t in self.tasks.values() 
                           if t.status == TaskStatus.ACTIVE])
        
        # 如果有空闲槽位，从队列中取出任务
        while active_count < max_concurrent:
            task_id = self.task_queue.get_next_task()
            if not task_id:
                break
            
            task = self.tasks.get(task_id)
            if not task:
                continue
            
            # 启动下载
            if self._start_download(task):
                active_count += 1
            else:
                # 下载启动失败，将任务放回队列
                self.task_queue.add_task(task_id, priority=TaskPriority.NORMAL)

    def _start_download(self, task: DownloadTask) -> bool:
        """启动下载任务"""
        try:
            # 准备下载选项
            options = task.options.copy()
            options["dir"] = task.directory
            if task.filename:
                options["out"] = task.filename
            
            # 调用 aria2c 添加任务
            gid = self.aria2_client.add_uri([task.url], options)
            if not gid:
                logger.error(f"添加下载任务失败: {task.url}")
                task.status = TaskStatus.ERROR
                task.error_message = "添加下载任务失败"
                return False
            
            # 更新任务信息
            task.gid = gid
            task.status = TaskStatus.ACTIVE
            task.updated_at = datetime.now()
            self.gid_to_task_id[gid] = task.id
            
            # 从队列中移除
            self.task_queue.remove_task(task.id)
            
            # 触发回调
            self._emit_event("task_updated", task)
            
            logger.info(f"开始下载任务: {task.id} -> {gid}")
            return True
            
        except Exception as e:
            logger.error(f"启动下载任务失败: {e}")
            task.status = TaskStatus.ERROR
            task.error_message = str(e)
            self._emit_event("task_error", task)
            return False

    def _event_loop(self):
        """事件处理循环"""
        while self._running:
            try:
                # 处理事件队列
                try:
                    event = self._event_queue.get(timeout=0.1)
                    event_type, data = event
                    
                    if event_type == "status_update":
                        self._emit_event("status_updated", data)
                    
                except Empty:
                    pass
                    
            except Exception as e:
                logger.error(f"事件处理循环错误: {e}")
                time.sleep(1.0)

    def get_global_statistics(self) -> Dict[str, Any]:
        """获取全局统计信息"""
        if not self.aria2_client.is_connected():
            return {}
        
        try:
            stat = self.aria2_client.get_global_stat()
            if not stat:
                return {}
            
            return {
                "download_speed": float(stat.get("downloadSpeed", 0)),
                "upload_speed": float(stat.get("uploadSpeed", 0)),
                "num_active": int(stat.get("numActive", 0)),
                "num_waiting": int(stat.get("numWaiting", 0)),
                "num_stopped": int(stat.get("numStopped", 0)),
            }
        except Exception as e:
            logger.error(f"获取全局统计信息失败: {e}")
            return {}

    def set_max_concurrent(self, count: int):
        """设置最大并发任务数"""
        self.config_manager.set("download.max_concurrent_downloads", count)
        self.config_manager.save()

    def set_speed_limit(self, download_limit: int, upload_limit: int = 0):
        """设置速度限制（KB/s）"""
        options = {
            "max-overall-download-limit": str(download_limit * 1024),  # 转换为字节
            "max-overall-upload-limit": str(upload_limit * 1024),
        }
        
        if self.aria2_client.is_connected():
            self.aria2_client.change_global_options(options)
        
        # 保存到配置
        self.config_manager.set("network.max_download_limit", download_limit)
        self.config_manager.set("network.max_upload_limit", upload_limit)
        self.config_manager.save()

    def __enter__(self):
        """上下文管理器入口"""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.stop()


if __name__ == "__main__":
    # 测试代码
    import sys
    
    logging.basicConfig(level=logging.INFO)
    
    # 创建配置管理器
    config = ConfigManager()
    
    # 创建下载管理器
    manager = DownloadManager(config)
    
    # 启动管理器
    if not manager.start():
        print("❌ 下载管理器启动失败")
        sys.exit(1)
    
    print("✅ 下载管理器启动成功")
    
    # 添加测试任务
    test_url = "http://example.com/test.zip"
    task_id = manager.add_task(test_url)
    
    if task_id:
        print(f"✅ 添加测试任务: {task_id}")
    else:
        print("❌ 添加测试任务失败")
    
    # 运行一段时间
    import time
    time.sleep(5)
    
    # 获取任务列表
    tasks = manager.get_all_tasks()
    print(f"任务数量: {len(tasks)}")
    
    for task in tasks:
        print(f"任务 {task.id}: {task.status.value} - {task.progress:.1f}%")
    
    # 停止管理器
    manager.stop()
    print("✅ 下载管理器已停止")
