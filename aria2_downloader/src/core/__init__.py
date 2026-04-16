"""
Core modules for aria2_downloader
"""

from .aria2_client import Aria2Client
from .download_manager import DownloadManager
from .task_queue import TaskQueue
from .config_manager import ConfigManager

__all__ = [
    "Aria2Client",
    "DownloadManager",
    "TaskQueue",
    "ConfigManager",
]