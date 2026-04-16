"""
主窗口模块
应用程序的主界面
"""

import logging
import sys
from typing import Optional

from PyQt5.QtCore import Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTableWidget, QTableWidgetItem,
    QHeaderView, QProgressBar, QMenuBar, QMenu, QAction,
    QToolBar, QStatusBar, QMessageBox, QSystemTrayIcon,
    QApplication, QStyle, QSplitter, QGroupBox, QGridLayout,
)

try:
    from ..core.download_manager import DownloadManager, DownloadTask, TaskStatus
    from ..core.config_manager import ConfigManager
except ImportError:
    from core.download_manager import DownloadManager, DownloadTask, TaskStatus
    from core.config_manager import ConfigManager
from .task_list import TaskList
from .add_task_dialog import AddTaskDialog
from .settings_dialog import SettingsDialog
from .resources import Resources

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """主窗口"""
    
    # 信号
    task_added = pyqtSignal(object)
    task_updated = pyqtSignal(object)
    task_completed = pyqtSignal(object)
    task_error = pyqtSignal(object)
    task_removed = pyqtSignal(object)
    status_updated = pyqtSignal(object)
    
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        """
        初始化主窗口
        
        Args:
            config_manager: 配置管理器实例
        """
        super().__init__()
        
        # 配置管理器
        self.config_manager = config_manager or ConfigManager()
        
        # 下载管理器
        self.download_manager = DownloadManager(self.config_manager)
        
        # 资源管理器
        self.resources = Resources()
        
        # 系统托盘
        self.tray_icon: Optional[QSystemTrayIcon] = None
        
        # 初始化UI
        self._init_ui()
        
        # 连接信号槽
        self._connect_signals()
        
        # 启动下载管理器
        self._start_download_manager()
        
        logger.info("主窗口初始化完成")

    def _init_ui(self):
        """初始化用户界面"""
        # 设置窗口属性
        self.setWindowTitle("aria2 下载管理器")
        self.setGeometry(100, 100, 1200, 800)
        
        # 设置窗口图标
        app_icon = self.resources.get_icon("app")
        if app_icon:
            self.setWindowIcon(app_icon)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)
        
        # 创建菜单栏
        self._create_menu_bar()
        
        # 创建工具栏
        self._create_tool_bar()
        
        # 创建状态栏
        self._create_status_bar()
        
        # 创建主内容区域
        self._create_main_content(main_layout)
        
        # 创建系统托盘
        self._create_system_tray()
        
        # 应用样式
        self._apply_styles()

    def _create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        add_action = QAction("添加任务(&A)", self)
        add_action.setShortcut("Ctrl+N")
        add_action.triggered.connect(self._on_add_task)
        file_menu.addAction(add_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑(&E)")
        
        pause_action = QAction("暂停选中任务(&P)", self)
        pause_action.setShortcut("Ctrl+P")
        pause_action.triggered.connect(self._on_pause_selected)
        edit_menu.addAction(pause_action)
        
        resume_action = QAction("继续选中任务(&R)", self)
        resume_action.setShortcut("Ctrl+R")
        resume_action.triggered.connect(self._on_resume_selected)
        edit_menu.addAction(resume_action)
        
        remove_action = QAction("删除选中任务(&D)", self)
        remove_action.setShortcut("Delete")
        remove_action.triggered.connect(self._on_remove_selected)
        edit_menu.addAction(remove_action)
        
        edit_menu.addSeparator()
        
        clear_completed_action = QAction("清空已完成任务(&C)", self)
        clear_completed_action.triggered.connect(self._on_clear_completed)
        edit_menu.addAction(clear_completed_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图(&V)")
        
        refresh_action = QAction("刷新(&R)", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self._on_refresh)
        view_menu.addAction(refresh_action)
        
        view_menu.addSeparator()
        
        show_toolbar_action = QAction("显示工具栏", self)
        show_toolbar_action.setCheckable(True)
        show_toolbar_action.setChecked(True)
        show_toolbar_action.triggered.connect(self._on_toggle_toolbar)
        view_menu.addAction(show_toolbar_action)
        
        show_statusbar_action = QAction("显示状态栏", self)
        show_statusbar_action.setCheckable(True)
        show_statusbar_action.setChecked(True)
        show_statusbar_action.triggered.connect(self._on_toggle_statusbar)
        view_menu.addAction(show_statusbar_action)
        
        # 设置菜单
        settings_menu = menubar.addMenu("设置(&S)")
        
        preferences_action = QAction("偏好设置(&P)...", self)
        preferences_action.triggered.connect(self._on_preferences)
        settings_menu.addAction(preferences_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)...", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _create_tool_bar(self):
        """创建工具栏"""
        toolbar = QToolBar("主工具栏")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # 添加任务按钮
        add_icon = self.resources.get_icon("add") or self.style().standardIcon(QStyle.SP_FileDialogNewFolder)
        self.add_button = QPushButton(add_icon, "添加任务")
        self.add_button.clicked.connect(self._on_add_task)
        toolbar.addWidget(self.add_button)
        
        toolbar.addSeparator()
        
        # 暂停按钮
        pause_icon = self.resources.get_icon("pause") or self.style().standardIcon(QStyle.SP_MediaPause)
        self.pause_button = QPushButton(pause_icon, "暂停")
        self.pause_button.clicked.connect(self._on_pause_selected)
        self.pause_button.setEnabled(False)
        toolbar.addWidget(self.pause_button)
        
        # 继续按钮
        resume_icon = self.resources.get_icon("resume") or self.style().standardIcon(QStyle.SP_MediaPlay)
        self.resume_button = QPushButton(resume_icon, "继续")
        self.resume_button.clicked.connect(self._on_resume_selected)
        self.resume_button.setEnabled(False)
        toolbar.addWidget(self.resume_button)
        
        # 删除按钮
        remove_icon = self.resources.get_icon("remove") or self.style().standardIcon(QStyle.SP_TrashIcon)
        self.remove_button = QPushButton(remove_icon, "删除")
        self.remove_button.clicked.connect(self._on_remove_selected)
        self.remove_button.setEnabled(False)
        toolbar.addWidget(self.remove_button)
        
        toolbar.addSeparator()
        
        # 清空已完成按钮
        clear_icon = self.resources.get_icon("clear") or self.style().standardIcon(QStyle.SP_DialogResetButton)
        self.clear_button = QPushButton(clear_icon, "清空已完成")
        self.clear_button.clicked.connect(self._on_clear_completed)
        toolbar.addWidget(self.clear_button)

    def _create_status_bar(self):
        """创建状态栏"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_bar.addWidget(self.status_label, 1)
        
        # 速度标签
        self.speed_label = QLabel("速度: 0 B/s")
        self.status_bar.addPermanentWidget(self.speed_label)
        
        # 任务计数标签
        self.task_count_label = QLabel("任务: 0/0")
        self.status_bar.addPermanentWidget(self.task_count_label)

    def _create_main_content(self, main_layout: QVBoxLayout):
        """创建主内容区域"""
        # 创建分割器
        splitter = QSplitter(Qt.Vertical)
        
        # 任务列表
        self.task_list = TaskList()
        splitter.addWidget(self.task_list)
        
        # 详细信息面板
        details_widget = self._create_details_panel()
        splitter.addWidget(details_widget)
        
        # 设置分割器比例
        splitter.setSizes([600, 200])
        
        main_layout.addWidget(splitter)

    def _create_details_panel(self) -> QWidget:
        """创建详细信息面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # 任务信息组
        info_group = QGroupBox("任务信息")
        info_layout = QGridLayout(info_group)
        
        # 文件名
        info_layout.addWidget(QLabel("文件名:"), 0, 0)
        self.filename_label = QLabel("")
        info_layout.addWidget(self.filename_label, 0, 1)
        
        # 文件大小
        info_layout.addWidget(QLabel("文件大小:"), 1, 0)
        self.size_label = QLabel("")
        info_layout.addWidget(self.size_label, 1, 1)
        
        # 下载速度
        info_layout.addWidget(QLabel("下载速度:"), 2, 0)
        self.task_speed_label = QLabel("")
        info_layout.addWidget(self.task_speed_label, 2, 1)
        
        # 剩余时间
        info_layout.addWidget(QLabel("剩余时间:"), 3, 0)
        self.eta_label = QLabel("")
        info_layout.addWidget(self.eta_label, 3, 1)
        
        # 下载链接
        info_layout.addWidget(QLabel("下载链接:"), 4, 0)
        self.url_label = QLabel("")
        self.url_label.setWordWrap(True)
        info_layout.addWidget(self.url_label, 4, 1)
        
        info_layout.setColumnStretch(1, 1)
        layout.addWidget(info_group)
        
        # 进度条组
        progress_group = QGroupBox("下载进度")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        progress_layout.addWidget(self.progress_bar)
        
        layout.addWidget(progress_group)
        
        # 按钮组
        button_layout = QHBoxLayout()
        
        self.pause_resume_button = QPushButton("暂停")
        self.pause_resume_button.clicked.connect(self._on_pause_resume_current)
        button_layout.addWidget(self.pause_resume_button)
        
        self.open_file_button = QPushButton("打开文件")
        self.open_file_button.clicked.connect(self._on_open_file)
        self.open_file_button.setEnabled(False)
        button_layout.addWidget(self.open_file_button)
        
        self.open_folder_button = QPushButton("打开文件夹")
        self.open_folder_button.clicked.connect(self._on_open_folder)
        self.open_folder_button.setEnabled(False)
        button_layout.addWidget(self.open_folder_button)
        
        layout.addLayout(button_layout)
        
        return panel

    def _create_system_tray(self):
        """创建系统托盘"""
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = QSystemTrayIcon(self)
            
            # 设置托盘图标
            tray_icon = self.resources.get_icon("tray") or self.windowIcon()
            self.tray_icon.setIcon(tray_icon)
            
            # 创建托盘菜单
            tray_menu = QMenu()
            
            show_action = QAction("显示主窗口", self)
            show_action.triggered.connect(self.show_normal)
            tray_menu.addAction(show_action)
            
            tray_menu.addSeparator()
            
            add_task_action = QAction("添加任务", self)
            add_task_action.triggered.connect(self._on_add_task)
            tray_menu.addAction(add_task_action)
            
            tray_menu.addSeparator()
            
            exit_action = QAction("退出", self)
            exit_action.triggered.connect(self.close)
            tray_menu.addAction(exit_action)
            
            self.tray_icon.setContextMenu(tray_menu)
            
            # 连接信号
            self.tray_icon.activated.connect(self._on_tray_activated)
            
            # 显示托盘图标
            self.tray_icon.show()

    def _apply_styles(self):
        """应用样式"""
        # 加载样式表
        style_sheet = self.resources.get_style_sheet()
        if style_sheet:
            self.setStyleSheet(style_sheet)
        
        # 设置字体
        font_size = self.config_manager.get("ui.font_size", 12)
        font = QFont()
        font.setPointSize(font_size)
        QApplication.setFont(font)

    def _connect_signals(self):
        """连接信号槽"""
        # 任务列表信号
        self.task_list.task_selected.connect(self._on_task_selected)
        self.task_list.task_double_clicked.connect(self._on_task_double_clicked)
        
        # 下载管理器信号
        self.task_added.connect(self._on_task_added)
        self.task_updated.connect(self._on_task_updated)
        self.task_completed.connect(self._on_task_completed)
        self.task_error.connect(self._on_task_error)
        self.task_removed.connect(self._on_task_removed)
        self.status_updated.connect(self._on_status_updated)

        self.download_manager.register_callback("task_added", self.task_added.emit)
        self.download_manager.register_callback("task_updated", self.task_updated.emit)
        self.download_manager.register_callback("task_completed", self.task_completed.emit)
        self.download_manager.register_callback("task_error", self.task_error.emit)
        self.download_manager.register_callback("task_removed", self.task_removed.emit)
        self.download_manager.register_callback("status_updated", self.status_updated.emit)
        
        # 定时器更新
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self._on_update_timer)
        self.update_timer.start(1000)  # 1秒更新一次

    def _start_download_manager(self):
        """启动下载管理器"""
        if not self.download_manager.start():
            QMessageBox.critical(
                self,
                "错误",
                "无法启动下载管理器。请检查 aria2c 是否已安装并运行。"
            )
            logger.error("下载管理器启动失败")

    # ==================== 事件处理 ====================

    def _on_add_task(self):
        """添加任务"""
        dialog = AddTaskDialog(self)
        if dialog.exec_() == AddTaskDialog.Accepted:
            urls = dialog.get_urls()
            options = dialog.get_options()
            
            for url in urls:
                task_id = self.download_manager.add_task(
                    url=url,
                    filename=options.get("out", ""),
                    directory=options.get("dir", ""),
                    options=options,
                )
                
                if task_id:
                    logger.info(f"添加任务成功: {task_id}")
                else:
                    QMessageBox.warning(self, "警告", f"添加任务失败: {url}")

    def _on_pause_selected(self):
        """暂停选中任务"""
        selected_ids = self.task_list.get_selected_task_ids()
        for task_id in selected_ids:
            task = self.download_manager.get_task(task_id)
            if task and task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]:
                self.download_manager.pause_task(task_id)

    def _on_resume_selected(self):
        """继续选中任务"""
        selected_ids = self.task_list.get_selected_task_ids()
        for task_id in selected_ids:
            task = self.download_manager.get_task(task_id)
            if task and task.status == TaskStatus.PAUSED:
                self.download_manager.resume_task(task_id)

    def _on_remove_selected(self):
        """删除选中任务"""
        selected_ids = self.task_list.get_selected_task_ids()
        if not selected_ids:
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除 {len(selected_ids)} 个任务吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for task_id in selected_ids:
                self.download_manager.remove_task(task_id, remove_files=False)

    def _on_clear_completed(self):
        """清空已完成任务"""
        completed_tasks = self.download_manager.get_completed_tasks()
        if not completed_tasks:
            return
        
        reply = QMessageBox.question(
            self,
            "确认清空",
            f"确定要清空 {len(completed_tasks)} 个已完成任务吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.download_manager.clear_completed_tasks()
            self.task_list.update_tasks(self.download_manager.get_all_tasks())

    def _on_refresh(self):
        """刷新"""
        self.task_list.update_tasks(self.download_manager.get_all_tasks())

    def _on_toggle_toolbar(self, checked: bool):
        """切换工具栏显示"""
        self.toolBarArea(self.toolBarWidget).setVisible(checked)

    def _on_toggle_statusbar(self, checked: bool):
        """切换状态栏显示"""
        self.status_bar.setVisible(checked)

    def _on_preferences(self):
        """偏好设置"""
        dialog = SettingsDialog(self.config_manager, self)
        if dialog.exec_() == SettingsDialog.Accepted:
            # 重新加载配置
            self.config_manager.load()
            
            # 应用新配置
            self._apply_styles()
            
            # 更新下载管理器配置
            self._update_download_manager_config()
            
            logger.info("偏好设置已更新")

    def _on_about(self):
        """关于对话框"""
        about_text = """
        <h2>aria2 下载管理器</h2>
        <p>版本: 0.1.0</p>
        <p>基于 PyQt5 和 aria2c 的桌面下载管理器</p>
        <p>功能特性:</p>
        <ul>
            <li>多协议支持 (HTTP/HTTPS, FTP, SFTP, BitTorrent, Metalink)</li>
            <li>实时下载进度监控</li>
            <li>任务队列和优先级管理</li>
            <li>断点续传支持</li>
            <li>系统托盘支持</li>
        </ul>
        <p>依赖:</p>
        <ul>
            <li>Python 3.8+</li>
            <li>PyQt5</li>
            <li>aria2c</li>
        </ul>
        <p>© 2023 aria2_downloader 项目</p>
        """
        
        QMessageBox.about(self, "关于 aria2 下载管理器", about_text)

    def _on_tray_activated(self, reason):
        """托盘图标激活"""
        if reason == QSystemTrayIcon.DoubleClick:
            if self.isVisible():
                if self.isMinimized():
                    self.showNormal()
                else:
                    self.hide()
            else:
                self.showNormal()
                self.activateWindow()

    def _on_task_selected(self, task_id: str):
        """任务选中"""
        task = self.download_manager.get_task(task_id)
        if task:
            self._update_task_details(task)
            
            # 更新按钮状态
            self._update_button_states(task)

    def _on_task_double_clicked(self, task_id: str):
        """任务双击"""
        task = self.download_manager.get_task(task_id)
        if task and task.status == TaskStatus.COMPLETED:
            self._on_open_file()

    def _on_task_added(self, task: DownloadTask):
        """任务添加回调"""
        self.task_list.add_task(task)
        self._update_status_bar()

    def _on_task_updated(self, task: DownloadTask):
        """任务更新回调"""
        self.task_list.update_task(task)
        
        # 如果当前选中的任务被更新，更新详细信息
        selected_ids = self.task_list.get_selected_task_ids()
        if task.id in selected_ids:
            self._update_task_details(task)
            self._update_button_states(task)
        
        self._update_status_bar()

    def _on_task_completed(self, task: DownloadTask):
        """任务完成回调"""
        self.task_list.update_task(task)
        
        # 显示通知
        if self.config_manager.get("notifications.download_complete", True):
            self._show_notification("下载完成", f"{task.filename} 下载完成")
        
        self._update_status_bar()

    def _on_task_error(self, task: DownloadTask):
        """任务错误回调"""
        self.task_list.update_task(task)
        
        # 显示通知
        if self.config_manager.get("notifications.download_failed", True):
            self._show_notification("下载失败", f"{task.filename} 下载失败: {task.error_message}")
        
        self._update_status_bar()

    def _on_task_removed(self, task: DownloadTask):
        """任务移除回调"""
        self.task_list.remove_task(task.id)
        
        # 如果当前选中的任务被移除，清空详细信息
        selected_ids = self.task_list.get_selected_task_ids()
        if task.id in selected_ids:
            self._clear_task_details()
        
        self._update_status_bar()

    def _on_status_updated(self, data):
        """状态更新回调"""
        # 可以在这里处理全局状态更新
        pass

    def _on_update_timer(self):
        """定时器更新"""
        # 更新全局速度
        stats = self.download_manager.get_global_statistics()
        if stats:
            speed = stats.get("download_speed", 0)
            self.speed_label.setText(f"速度: {self._format_speed(speed)}")
        
        # 更新任务计数
        all_tasks = self.download_manager.get_all_tasks()
        active_tasks = self.download_manager.get_active_tasks()
        self.task_count_label.setText(f"任务: {len(active_tasks)}/{len(all_tasks)}")

    def _on_pause_resume_current(self):
        """暂停/继续当前任务"""
        selected_ids = self.task_list.get_selected_task_ids()
        if not selected_ids:
            return
        
        task_id = selected_ids[0]
        task = self.download_manager.get_task(task_id)
        if not task:
            return
        
        if task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]:
            self.download_manager.pause_task(task_id)
        elif task.status == TaskStatus.PAUSED:
            self.download_manager.resume_task(task_id)

    def _on_open_file(self):
        """打开文件"""
        selected_ids = self.task_list.get_selected_task_ids()
        if not selected_ids:
            return
        
        task_id = selected_ids[0]
        task = self.download_manager.get_task(task_id)
        if not task or task.status != TaskStatus.COMPLETED:
            return
        
        # TODO: 实现打开文件功能
        logger.info(f"打开文件: {task.filename}")

    def _on_open_folder(self):
        """打开文件夹"""
        selected_ids = self.task_list.get_selected_task_ids()
        if not selected_ids:
            return
        
        task_id = selected_ids[0]
        task = self.download_manager.get_task(task_id)
        if not task:
            return
        
        # TODO: 实现打开文件夹功能
        logger.info(f"打开文件夹: {task.directory}")

    # ==================== 工具方法 ====================

    def _update_task_details(self, task: DownloadTask):
        """更新任务详细信息"""
        # 文件名
        self.filename_label.setText(task.filename or "未知")
        
        # 文件大小
        if task.size > 0:
            self.size_label.setText(self._format_size(task.size))
        else:
            self.size_label.setText("未知")
        
        # 下载速度
        self.task_speed_label.setText(self._format_speed(task.speed))
        
        # 剩余时间
        if task.speed > 0 and task.size > task.downloaded:
            remaining = (task.size - task.downloaded) / task.speed
            self.eta_label.setText(self._format_time(remaining))
        else:
            self.eta_label.setText("未知")
        
        # 下载链接
        self.url_label.setText(task.url)
        
        # 进度条
        self.progress_bar.setValue(int(task.progress))
        
        # 更新按钮文本
        if task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]:
            self.pause_resume_button.setText("暂停")
        elif task.status == TaskStatus.PAUSED:
            self.pause_resume_button.setText("继续")
        else:
            self.pause_resume_button.setText("暂停")
        
        # 启用/禁用按钮
        self.open_file_button.setEnabled(task.status == TaskStatus.COMPLETED)
        self.open_folder_button.setEnabled(task.status == TaskStatus.COMPLETED)

    def _clear_task_details(self):
        """清空任务详细信息"""
        self.filename_label.setText("")
        self.size_label.setText("")
        self.task_speed_label.setText("")
        self.eta_label.setText("")
        self.url_label.setText("")
        self.progress_bar.setValue(0)
        
        self.pause_resume_button.setText("暂停")
        self.open_file_button.setEnabled(False)
        self.open_folder_button.setEnabled(False)

    def _update_button_states(self, task: DownloadTask):
        """更新按钮状态"""
        # 根据任务状态更新工具栏按钮
        selected_ids = self.task_list.get_selected_task_ids()
        selected_tasks = [
            selected_task
            for task_id in selected_ids
            if (selected_task := self.download_manager.get_task(task_id)) is not None
        ]

        can_pause = any(
            selected_task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]
            for selected_task in selected_tasks
        )
        can_resume = any(
            selected_task.status == TaskStatus.PAUSED
            for selected_task in selected_tasks
        )

        self.pause_button.setEnabled(can_pause)
        self.resume_button.setEnabled(can_resume)
        self.remove_button.setEnabled(bool(selected_tasks))
        self.pause_resume_button.setEnabled(
            task.status in [TaskStatus.ACTIVE, TaskStatus.WAITING, TaskStatus.PAUSED]
        )

    def _update_status_bar(self):
        """更新状态栏"""
        # 更新状态标签
        all_tasks = self.download_manager.get_all_tasks()
        active_tasks = [t for t in all_tasks if t.status in [TaskStatus.ACTIVE, TaskStatus.WAITING]]
        completed_tasks = [t for t in all_tasks if t.status == TaskStatus.COMPLETED]
        
        status_text = f"就绪 | 活动任务: {len(active_tasks)} | 已完成: {len(completed_tasks)}"
        self.status_label.setText(status_text)

    def _update_download_manager_config(self):
        """更新下载管理器配置"""
        # 更新并发数
        max_concurrent = self.config_manager.get("download.max_concurrent_downloads", 5)
        self.download_manager.set_max_concurrent(max_concurrent)
        
        # 更新速度限制
        download_limit = self.config_manager.get("network.max_download_limit", 0)
        upload_limit = self.config_manager.get("network.max_upload_limit", 0)
        self.download_manager.set_speed_limit(download_limit, upload_limit)

    def _show_notification(self, title: str, message: str):
        """显示通知"""
        if self.tray_icon and self.tray_icon.isVisible():
            self.tray_icon.showMessage(title, message, QSystemTrayIcon.Information, 3000)
        else:
            # 如果没有系统托盘，在状态栏显示
            self.status_bar.showMessage(message, 3000)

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
            return f"{hours}小时{minutes}分{secs}秒"
        elif minutes > 0:
            return f"{minutes}分{secs}秒"
        else:
            return f"{secs}秒"

    # ==================== 窗口事件 ====================

    def closeEvent(self, event):
        """关闭事件"""
        if self.config_manager.get("ui.close_to_tray", False) and self.tray_icon:
            self.hide()
            event.ignore()
        else:
            # 停止下载管理器
            self.download_manager.stop()
            
            # 保存配置
            self.config_manager.save()
            
            # 退出应用程序
            if self.tray_icon:
                self.tray_icon.hide()
            
            event.accept()

    def show_normal(self):
        """显示窗口（从托盘恢复）"""
        self.show()
        self.activateWindow()
        self.raise_()

    # ==================== 属性 ====================

    @property
    def toolBarWidget(self):
        """获取工具栏部件"""
        return self.findChild(QToolBar)


if __name__ == "__main__":
    # 测试代码
    import sys
    
    logging.basicConfig(level=logging.INFO)
    
    app = QApplication(sys.argv)
    app.setApplicationName("aria2_downloader")
    app.setOrganizationName("aria2_downloader")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())
