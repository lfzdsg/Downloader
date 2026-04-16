"""
任务列表组件
显示和管理下载任务列表
"""

import logging
from typing import List, Optional

from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QIcon, QBrush, QColor, QFont
from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView, QMenu,
    QAction, QAbstractItemView, QStyledItemDelegate, QStyleOptionViewItem,
)

try:
    from ..core.download_manager import DownloadTask, TaskStatus
except ImportError:
    from core.download_manager import DownloadTask, TaskStatus

logger = logging.getLogger(__name__)


class ProgressBarDelegate(QStyledItemDelegate):
    """进度条委托，用于在表格中显示进度条"""
    
    def paint(self, painter, option, index):
        """绘制进度条"""
        if index.column() == 3:  # 进度列
            progress = index.data(Qt.DisplayRole)
            if progress is not None:
                # 保存原始样式选项
                option = QStyleOptionViewItem(option)
                self.initStyleOption(option, index)
                
                # 绘制背景
                painter.save()
                painter.setRenderHint(painter.Antialiasing)
                
                # 进度条矩形
                rect = option.rect.adjusted(2, 2, -2, -2)
                
                # 背景
                painter.setBrush(QBrush(QColor(230, 230, 230)))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(rect, 3, 3)
                
                # 进度
                if progress > 0:
                    progress_width = int(rect.width() * progress / 100)
                    progress_rect = rect.adjusted(0, 0, progress_width - rect.width(), 0)
                    
                    # 根据进度选择颜色
                    if progress < 30:
                        color = QColor(255, 100, 100)  # 红色
                    elif progress < 70:
                        color = QColor(255, 200, 50)   # 黄色
                    else:
                        color = QColor(100, 200, 100)  # 绿色
                    
                    painter.setBrush(QBrush(color))
                    painter.drawRoundedRect(progress_rect, 3, 3)
                
                # 文本
                painter.setPen(QColor(50, 50, 50))
                font = painter.font()
                font.setPointSize(8)
                painter.setFont(font)
                
                text_rect = rect
                painter.drawText(text_rect, Qt.AlignCenter, f"{progress:.1f}%")
                
                painter.restore()
                return
        
        # 其他列使用默认绘制
        super().paint(painter, option, index)


class TaskList(QTableWidget):
    """任务列表组件"""
    
    # 信号
    task_selected = pyqtSignal(str)           # 任务选中
    task_double_clicked = pyqtSignal(str)     # 任务双击
    context_menu_requested = pyqtSignal(str, QMenu)  # 上下文菜单请求
    
    def __init__(self, parent=None):
        """初始化任务列表"""
        super().__init__(parent)
        
        # 初始化UI
        self._init_ui()
        
        # 任务ID到行号的映射
        self._task_id_to_row: dict[str, int] = {}
        
        # 选中任务ID列表
        self._selected_task_ids: List[str] = []
        
        logger.info("任务列表初始化完成")

    def _init_ui(self):
        """初始化用户界面"""
        # 设置表格属性
        self.setColumnCount(7)
        self.setHorizontalHeaderLabels([
            "状态", "文件名", "大小", "进度", "速度", "剩余时间", "添加时间"
        ])
        
        # 设置表格行为
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        
        # 设置列宽
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # 状态
        header.setSectionResizeMode(1, QHeaderView.Stretch)           # 文件名
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # 大小
        header.setSectionResizeMode(3, QHeaderView.Fixed)             # 进度
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 速度
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # 剩余时间
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)  # 添加时间
        
        self.setColumnWidth(3, 150)  # 进度列宽度
        
        # 设置垂直头
        self.verticalHeader().setVisible(False)
        
        # 设置委托
        self.setItemDelegateForColumn(3, ProgressBarDelegate(self))
        
        # 连接信号
        self.itemSelectionChanged.connect(self._on_selection_changed)
        self.itemDoubleClicked.connect(self._on_item_double_clicked)
        self.customContextMenuRequested.connect(self._on_context_menu)
        
        # 启用上下文菜单
        self.setContextMenuPolicy(Qt.CustomContextMenu)

    def add_task(self, task: DownloadTask):
        """添加任务到列表"""
        row = self.rowCount()
        self.insertRow(row)
        
        # 保存映射
        self._task_id_to_row[task.id] = row
        
        # 更新行数据
        self._update_row(row, task)
        
        # 排序
        self.sortByColumn(6, Qt.DescendingOrder)  # 按添加时间降序

    def update_task(self, task: DownloadTask):
        """更新任务信息"""
        row = self._task_id_to_row.get(task.id)
        if row is not None:
            self._update_row(row, task)

    def remove_task(self, task_id: str):
        """从列表中移除任务"""
        row = self._task_id_to_row.get(task_id)
        if row is not None:
            self.removeRow(row)
            
            # 更新映射
            del self._task_id_to_row[task_id]
            
            # 更新其他行的映射
            for tid, r in list(self._task_id_to_row.items()):
                if r > row:
                    self._task_id_to_row[tid] = r - 1

    def update_tasks(self, tasks: List[DownloadTask]):
        """批量更新任务列表"""
        # 清空表格
        self.setRowCount(0)
        self._task_id_to_row.clear()
        
        # 添加所有任务
        for task in tasks:
            self.add_task(task)

    def get_selected_task_ids(self) -> List[str]:
        """获取选中的任务ID列表"""
        return self._selected_task_ids.copy()

    def get_task_at_row(self, row: int) -> Optional[str]:
        """获取指定行的任务ID"""
        for task_id, r in self._task_id_to_row.items():
            if r == row:
                return task_id
        return None

    # ==================== 内部方法 ====================

    def _update_row(self, row: int, task: DownloadTask):
        """更新行数据"""
        # 状态列
        status_item = self._create_status_item(task.status)
        self.setItem(row, 0, status_item)
        
        # 文件名列
        filename_item = QTableWidgetItem(task.filename or task.url.split('/')[-1])
        filename_item.setData(Qt.UserRole, task.id)  # 保存任务ID
        self.setItem(row, 1, filename_item)
        
        # 大小列
        size_text = self._format_size(task.size) if task.size > 0 else "未知"
        size_item = QTableWidgetItem(size_text)
        size_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setItem(row, 2, size_item)
        
        # 进度列
        progress_item = QTableWidgetItem()
        progress_item.setData(Qt.DisplayRole, task.progress)
        progress_item.setTextAlignment(Qt.AlignCenter)
        self.setItem(row, 3, progress_item)
        
        # 速度列
        speed_text = self._format_speed(task.speed) if task.speed > 0 else "0 B/s"
        speed_item = QTableWidgetItem(speed_text)
        speed_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setItem(row, 4, speed_item)
        
        # 剩余时间列
        eta_text = self._calculate_eta(task) if task.speed > 0 and task.size > task.downloaded else "未知"
        eta_item = QTableWidgetItem(eta_text)
        eta_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.setItem(row, 5, eta_item)
        
        # 添加时间列
        time_text = task.created_at.strftime("%Y-%m-%d %H:%M:%S")
        time_item = QTableWidgetItem(time_text)
        time_item.setTextAlignment(Qt.AlignCenter)
        self.setItem(row, 6, time_item)
        
        # 根据状态设置行颜色
        self._apply_row_style(row, task.status)

    def _create_status_item(self, status: TaskStatus) -> QTableWidgetItem:
        """创建状态项"""
        status_text = {
            TaskStatus.WAITING: "等待",
            TaskStatus.ACTIVE: "下载中",
            TaskStatus.PAUSED: "已暂停",
            TaskStatus.COMPLETED: "已完成",
            TaskStatus.ERROR: "错误",
            TaskStatus.REMOVED: "已移除",
        }.get(status, "未知")
        
        item = QTableWidgetItem(status_text)
        item.setTextAlignment(Qt.AlignCenter)
        
        # 根据状态设置颜色
        color_map = {
            TaskStatus.WAITING: QColor(100, 100, 200),   # 蓝色
            TaskStatus.ACTIVE: QColor(50, 150, 50),      # 绿色
            TaskStatus.PAUSED: QColor(200, 150, 50),     # 橙色
            TaskStatus.COMPLETED: QColor(100, 100, 100), # 灰色
            TaskStatus.ERROR: QColor(200, 50, 50),       # 红色
            TaskStatus.REMOVED: QColor(150, 150, 150),   # 浅灰色
        }
        
        if status in color_map:
            item.setForeground(QBrush(color_map[status]))
        
        # 设置字体加粗
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        
        return item

    def _apply_row_style(self, row: int, status: TaskStatus):
        """应用行样式"""
        # 根据状态设置背景色
        bg_color_map = {
            TaskStatus.COMPLETED: QColor(240, 255, 240),  # 浅绿色
            TaskStatus.ERROR: QColor(255, 240, 240),      # 浅红色
            TaskStatus.PAUSED: QColor(255, 250, 240),     # 浅橙色
        }
        
        if status in bg_color_map:
            for col in range(self.columnCount()):
                item = self.item(row, col)
                if item:
                    item.setBackground(QBrush(bg_color_map[status]))

    def _calculate_eta(self, task: DownloadTask) -> str:
        """计算剩余时间"""
        if task.speed <= 0 or task.size <= task.downloaded:
            return "未知"
        
        remaining_bytes = task.size - task.downloaded
        seconds = remaining_bytes / task.speed
        
        return self._format_time(seconds)

    @staticmethod
    def _format_speed(speed_bytes: float) -> str:
        """格式化速度"""
        if speed_bytes >= 1024 * 1024:  # MB/s
            return f"{speed_bytes / (1024 * 1024):.2f} MB/s"
        elif speed_bytes >= 1024:  # KB/s
            return f"{speed_bytes / 1024:.2f} KB/s"
        else:  # B/s
            return f"{speed_bytes:.0f} B/s"

    @staticmethod
    def _format_size(size_bytes: float) -> str:
        """格式化大小"""
        if size_bytes >= 1024 * 1024 * 1024:  # GB
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
        elif size_bytes >= 1024 * 1024:  # MB
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        elif size_bytes >= 1024:  # KB
            return f"{size_bytes / 1024:.2f} KB"
        else:  # B
            return f"{size_bytes:.0f} B"

    @staticmethod
    def _format_time(seconds: float) -> str:
        """格式化时间"""
        if seconds < 0:
            return "未知"
        
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        elif minutes > 0:
            return f"{minutes}:{secs:02d}"
        else:
            return f"{secs}秒"

    # ==================== 事件处理 ====================

    def _on_selection_changed(self):
        """选中改变事件"""
        self._selected_task_ids.clear()
        
        selected_rows = set()
        for item in self.selectedItems():
            selected_rows.add(item.row())
        
        for row in selected_rows:
            task_id = self.get_task_at_row(row)
            if task_id:
                self._selected_task_ids.append(task_id)
                self.task_selected.emit(task_id)

    def _on_item_double_clicked(self, item):
        """项目双击事件"""
        row = item.row()
        task_id = self.get_task_at_row(row)
        if task_id:
            self.task_double_clicked.emit(task_id)

    def _on_context_menu(self, pos):
        """上下文菜单事件"""
        # 获取点击的行
        item = self.itemAt(pos)
        if not item:
            return
        
        row = item.row()
        task_id = self.get_task_at_row(row)
        if not task_id:
            return
        
        # 创建菜单
        menu = QMenu(self)
        
        # 根据任务状态添加菜单项
        task_item = self.item(row, 0)
        if task_item:
            status_text = task_item.text()
            
            if status_text in ["等待", "下载中"]:
                pause_action = QAction("暂停", menu)
                pause_action.triggered.connect(lambda: self._emit_context_action("pause", task_id))
                menu.addAction(pause_action)
            
            if status_text == "已暂停":
                resume_action = QAction("继续", menu)
                resume_action.triggered.connect(lambda: self._emit_context_action("resume", task_id))
                menu.addAction(resume_action)
            
            if status_text == "已完成":
                open_action = QAction("打开文件", menu)
                open_action.triggered.connect(lambda: self._emit_context_action("open", task_id))
                menu.addAction(open_action)
                
                open_folder_action = QAction("打开文件夹", menu)
                open_folder_action.triggered.connect(lambda: self._emit_context_action("open_folder", task_id))
                menu.addAction(open_folder_action)
            
            menu.addSeparator()
            
            remove_action = QAction("删除任务", menu)
            remove_action.triggered.connect(lambda: self._emit_context_action("remove", task_id))
            menu.addAction(remove_action)
            
            remove_with_files_action = QAction("删除任务和文件", menu)
            remove_with_files_action.triggered.connect(lambda: self._emit_context_action("remove_with_files", task_id))
            menu.addAction(remove_with_files_action)
        
        # 显示菜单
        menu.exec_(self.mapToGlobal(pos))

    def _emit_context_action(self, action: str, task_id: str):
        """发射上下文菜单动作信号"""
        # 这里可以通过信号将动作传递给父组件
        # 暂时使用日志记录
        logger.info(f"上下文菜单动作: {action} - {task_id}")

    # ==================== 公共方法 ====================

    def clear_all(self):
        """清空所有任务"""
        self.setRowCount(0)
        self._task_id_to_row.clear()
        self._selected_task_ids.clear()

    def get_task_count(self) -> int:
        """获取任务数量"""
        return self.rowCount()

    def find_task_row(self, task_id: str) -> Optional[int]:
        """查找任务所在行"""
        return self._task_id_to_row.get(task_id)

    def scroll_to_task(self, task_id: str):
        """滚动到指定任务"""
        row = self.find_task_row(task_id)
        if row is not None:
            self.scrollToItem(self.item(row, 0))


if __name__ == "__main__":
    # 测试代码
    import sys
    from datetime import datetime
    from PyQt5.QtWidgets import QApplication
    
    logging.basicConfig(level=logging.INFO)
    
    app = QApplication(sys.argv)
    
    # 创建测试任务
    test_tasks = [
        DownloadTask(
            id="test1",
            url="http://example.com/file1.zip",
            filename="file1.zip",
            status=TaskStatus.ACTIVE,
            progress=45.5,
            speed=1024 * 512,  # 512 KB/s
            size=1024 * 1024 * 100,  # 100 MB
            downloaded=1024 * 1024 * 45,  # 45 MB
            created_at=datetime.now(),
        ),
        DownloadTask(
            id="test2",
            url="http://example.com/file2.zip",
            filename="file2.zip",
            status=TaskStatus.PAUSED,
            progress=80.0,
            speed=0,
            size=1024 * 1024 * 200,  # 200 MB
            downloaded=1024 * 1024 * 160,  # 160 MB
            created_at=datetime.now(),
        ),
        DownloadTask(
            id="test3",
            url="http://example.com/file3.zip",
            filename="file3.zip",
            status=TaskStatus.COMPLETED,
            progress=100.0,
            speed=0,
            size=1024 * 1024 * 50,  # 50 MB
            downloaded=1024 * 1024 * 50,  # 50 MB
            created_at=datetime.now(),
        ),
        DownloadTask(
            id="test4",
            url="http://example.com/file4.zip",
            filename="file4.zip",
            status=TaskStatus.ERROR,
            progress=30.0,
            speed=0,
            size=1024 * 1024 * 150,  # 150 MB
            downloaded=1024 * 1024 * 45,  # 45 MB
            created_at=datetime.now(),
            error_message="连接超时",
        ),
    ]
    
    # 创建任务列表
    task_list = TaskList()
    task_list.update_tasks(test_tasks)
    task_list.resize(800, 400)
    task_list.setWindowTitle("任务列表测试")
    task_list.show()
    
    # 连接信号
    def on_task_selected(task_id):
        print(f"任务选中: {task_id}")
    
    def on_task_double_clicked(task_id):
        print(f"任务双击: {task_id}")
    
    task_list.task_selected.connect(on_task_selected)
    task_list.task_double_clicked.connect(on_task_double_clicked)
    
    sys.exit(app.exec_())
