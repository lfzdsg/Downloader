"""
GUI modules for aria2_downloader
"""

from .main_window import MainWindow
from .task_list import TaskList
from .add_task_dialog import AddTaskDialog
from .settings_dialog import SettingsDialog
from .resources import Resources

__all__ = [
    "MainWindow",
    "TaskList",
    "AddTaskDialog",
    "SettingsDialog",
    "Resources",
]