"""
设置对话框
用于配置应用程序设置
"""

import logging
from typing import Optional

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QFormLayout, QLineEdit, QSpinBox,
    QCheckBox, QComboBox, QGroupBox, QFileDialog, QMessageBox,
    QDialogButtonBox,
)

try:
    from ..core.config_manager import ConfigManager
except ImportError:
    from core.config_manager import ConfigManager

logger = logging.getLogger(__name__)


class SettingsDialog(QDialog):
    """设置对话框"""
    
    def __init__(self, config_manager: ConfigManager, parent=None):
        """初始化对话框"""
        super().__init__(parent)
        
        self.config_manager = config_manager
        
        self.setWindowTitle("偏好设置")
        self.setModal(True)
        self.resize(700, 500)
        
        # 初始化UI
        self._init_ui()
        
        # 加载配置
        self._load_config()
        
        logger.debug("设置对话框初始化完成")

    def _init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout(self)
        
        # 创建标签页
        tab_widget = QTabWidget()
        
        # 下载设置标签页
        download_tab = self._create_download_tab()
        tab_widget.addTab(download_tab, "下载设置")
        
        # 网络设置标签页
        network_tab = self._create_network_tab()
        tab_widget.addTab(network_tab, "网络设置")
        
        # 界面设置标签页
        ui_tab = self._create_ui_tab()
        tab_widget.addTab(ui_tab, "界面设置")
        
        # 通知设置标签页
        notification_tab = self._create_notification_tab()
        tab_widget.addTab(notification_tab, "通知设置")
        
        # 高级设置标签页
        advanced_tab = self._create_advanced_tab()
        tab_widget.addTab(advanced_tab, "高级设置")
        
        layout.addWidget(tab_widget)
        
        # 按钮区域
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply | QDialogButtonBox.RestoreDefaults
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        button_box.button(QDialogButtonBox.Apply).clicked.connect(self._on_apply)
        button_box.button(QDialogButtonBox.RestoreDefaults).clicked.connect(self._on_restore_defaults)
        
        layout.addWidget(button_box)

    def _create_download_tab(self) -> QWidget:
        """创建下载设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 下载目录
        dir_group = QGroupBox("下载目录")
        dir_layout = QHBoxLayout(dir_group)
        
        self.download_dir_edit = QLineEdit()
        self.download_dir_edit.setPlaceholderText("默认下载目录")
        dir_layout.addWidget(self.download_dir_edit)
        
        self.browse_dir_button = QPushButton("浏览...")
        self.browse_dir_button.clicked.connect(self._on_browse_download_dir)
        dir_layout.addWidget(self.browse_dir_button)
        
        layout.addWidget(dir_group)
        
        # 下载限制
        limit_group = QGroupBox("下载限制")
        limit_layout = QFormLayout(limit_group)
        
        # 最大并发任务数
        self.max_concurrent_spin = QSpinBox()
        self.max_concurrent_spin.setRange(1, 20)
        self.max_concurrent_spin.setValue(5)
        limit_layout.addRow("最大并发任务数:", self.max_concurrent_spin)
        
        # 每个任务最大连接数
        self.max_connections_spin = QSpinBox()
        self.max_connections_spin.setRange(1, 64)
        self.max_connections_spin.setValue(16)
        limit_layout.addRow("每个任务最大连接数:", self.max_connections_spin)
        
        # 分片数量
        self.split_spin = QSpinBox()
        self.split_spin.setRange(1, 20)
        self.split_spin.setValue(5)
        limit_layout.addRow("分片数量:", self.split_spin)
        
        # 最小分片大小
        self.min_split_size_combo = QComboBox()
        self.min_split_size_combo.addItems(["1M", "5M", "10M", "20M", "50M", "100M"])
        self.min_split_size_combo.setCurrentText("20M")
        limit_layout.addRow("最小分片大小:", self.min_split_size_combo)
        
        layout.addWidget(limit_group)
        
        # 下载行为
        behavior_group = QGroupBox("下载行为")
        behavior_layout = QVBoxLayout(behavior_group)
        
        self.continue_checkbox = QCheckBox("继续下载已存在的文件")
        behavior_layout.addWidget(self.continue_checkbox)
        
        self.always_resume_checkbox = QCheckBox("总是尝试恢复下载")
        behavior_layout.addWidget(self.always_resume_checkbox)
        
        layout.addWidget(behavior_group)
        
        layout.addStretch()
        
        return widget

    def _create_network_tab(self) -> QWidget:
        """创建网络设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 速度限制
        speed_group = QGroupBox("速度限制 (KB/s, 0表示无限制)")
        speed_layout = QFormLayout(speed_group)
        
        # 下载速度限制
        self.download_limit_spin = QSpinBox()
        self.download_limit_spin.setRange(0, 100000)
        self.download_limit_spin.setValue(0)
        self.download_limit_spin.setSuffix(" KB/s")
        speed_layout.addRow("下载速度限制:", self.download_limit_spin)
        
        # 上传速度限制
        self.upload_limit_spin = QSpinBox()
        self.upload_limit_spin.setRange(0, 100000)
        self.upload_limit_spin.setValue(0)
        self.upload_limit_spin.setSuffix(" KB/s")
        speed_layout.addRow("上传速度限制:", self.upload_limit_spin)
        
        layout.addWidget(speed_group)
        
        # 超时设置
        timeout_group = QGroupBox("超时设置")
        timeout_layout = QFormLayout(timeout_group)
        
        # 连接超时
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(10, 600)
        self.timeout_spin.setValue(60)
        self.timeout_spin.setSuffix(" 秒")
        timeout_layout.addRow("连接超时时间:", self.timeout_spin)
        
        # 重试次数
        self.retry_count_spin = QSpinBox()
        self.retry_count_spin.setRange(0, 50)
        self.retry_count_spin.setValue(5)
        timeout_layout.addRow("最大重试次数:", self.retry_count_spin)
        
        layout.addWidget(timeout_group)
        
        # 代理设置
        proxy_group = QGroupBox("代理设置")
        proxy_layout = QFormLayout(proxy_group)
        
        # 启用代理
        self.proxy_enabled_checkbox = QCheckBox("启用代理")
        self.proxy_enabled_checkbox.toggled.connect(self._on_proxy_enabled_toggled)
        proxy_layout.addRow(self.proxy_enabled_checkbox)
        
        # 代理类型
        self.proxy_type_combo = QComboBox()
        self.proxy_type_combo.addItems(["HTTP", "HTTPS", "SOCKS5"])
        proxy_layout.addRow("代理类型:", self.proxy_type_combo)
        
        # 代理主机
        self.proxy_host_edit = QLineEdit()
        self.proxy_host_edit.setPlaceholderText("127.0.0.1")
        proxy_layout.addRow("代理主机:", self.proxy_host_edit)
        
        # 代理端口
        self.proxy_port_edit = QLineEdit()
        self.proxy_port_edit.setPlaceholderText("8080")
        proxy_layout.addRow("代理端口:", self.proxy_port_edit)
        
        # 代理用户名
        self.proxy_user_edit = QLineEdit()
        proxy_layout.addRow("用户名:", self.proxy_user_edit)
        
        # 代理密码
        self.proxy_pass_edit = QLineEdit()
        self.proxy_pass_edit.setEchoMode(QLineEdit.Password)
        proxy_layout.addRow("密码:", self.proxy_pass_edit)
        
        layout.addWidget(proxy_group)
        
        layout.addStretch()
        
        return widget

    def _create_ui_tab(self) -> QWidget:
        """创建界面设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 主题设置
        theme_group = QGroupBox("主题设置")
        theme_layout = QFormLayout(theme_group)
        
        # 主题选择
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["系统默认", "浅色", "深色"])
        theme_layout.addRow("主题:", self.theme_combo)
        
        # 语言选择
        self.language_combo = QComboBox()
        self.language_combo.addItems(["简体中文", "English"])
        theme_layout.addRow("语言:", self.language_combo)
        
        # 字体大小
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 24)
        self.font_size_spin.setValue(12)
        theme_layout.addRow("字体大小:", self.font_size_spin)
        
        # 速度单位
        self.speed_unit_combo = QComboBox()
        self.speed_unit_combo.addItems(["自动", "KB/s", "MB/s"])
        theme_layout.addRow("速度显示单位:", self.speed_unit_combo)
        
        layout.addWidget(theme_group)
        
        # 窗口行为
        window_group = QGroupBox("窗口行为")
        window_layout = QVBoxLayout(window_group)
        
        self.auto_hide_completed_checkbox = QCheckBox("自动隐藏已完成任务")
        window_layout.addWidget(self.auto_hide_completed_checkbox)
        
        self.auto_hide_time_spin = QSpinBox()
        self.auto_hide_time_spin.setRange(0, 60)
        self.auto_hide_time_spin.setValue(0)
        self.auto_hide_time_spin.setSuffix(" 分钟 (0表示不隐藏)")
        window_layout.addWidget(self.auto_hide_time_spin)
        
        self.start_minimized_checkbox = QCheckBox("启动时最小化到系统托盘")
        window_layout.addWidget(self.start_minimized_checkbox)
        
        self.close_to_tray_checkbox = QCheckBox("关闭窗口时最小化到系统托盘")
        window_layout.addWidget(self.close_to_tray_checkbox)
        
        layout.addWidget(window_group)
        
        layout.addStretch()
        
        return widget

    def _create_notification_tab(self) -> QWidget:
        """创建通知设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 通知设置
        notification_group = QGroupBox("通知设置")
        notification_layout = QVBoxLayout(notification_group)
        
        self.download_complete_checkbox = QCheckBox("下载完成时显示通知")
        notification_layout.addWidget(self.download_complete_checkbox)
        
        self.download_failed_checkbox = QCheckBox("下载失败时显示通知")
        notification_layout.addWidget(self.download_failed_checkbox)
        
        self.all_tasks_complete_checkbox = QCheckBox("所有任务完成时显示通知")
        notification_layout.addWidget(self.all_tasks_complete_checkbox)
        
        layout.addWidget(notification_group)
        
        # 声音设置
        sound_group = QGroupBox("声音设置")
        sound_layout = QVBoxLayout(sound_group)
        
        self.play_sound_checkbox = QCheckBox("播放声音")
        self.play_sound_checkbox.toggled.connect(self._on_play_sound_toggled)
        sound_layout.addWidget(self.play_sound_checkbox)
        
        sound_file_layout = QHBoxLayout()
        self.sound_file_edit = QLineEdit()
        self.sound_file_edit.setPlaceholderText("声音文件路径")
        sound_file_layout.addWidget(self.sound_file_edit)
        
        self.browse_sound_button = QPushButton("浏览...")
        self.browse_sound_button.clicked.connect(self._on_browse_sound_file)
        sound_file_layout.addWidget(self.browse_sound_button)
        
        sound_layout.addLayout(sound_file_layout)
        
        layout.addWidget(sound_group)
        
        layout.addStretch()
        
        return widget

    def _create_advanced_tab(self) -> QWidget:
        """创建高级设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 日志设置
        log_group = QGroupBox("日志设置")
        log_layout = QFormLayout(log_group)
        
        # 日志级别
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        log_layout.addRow("日志级别:", self.log_level_combo)
        
        # 日志文件路径
        log_file_layout = QHBoxLayout()
        self.log_file_edit = QLineEdit()
        self.log_file_edit.setPlaceholderText("日志文件路径")
        log_file_layout.addWidget(self.log_file_edit)
        
        self.browse_log_button = QPushButton("浏览...")
        self.browse_log_button.clicked.connect(self._on_browse_log_file)
        log_file_layout.addWidget(self.browse_log_button)
        
        log_layout.addRow("日志文件:", log_file_layout)
        
        layout.addWidget(log_group)
        
        # 自动保存
        auto_save_group = QGroupBox("自动保存")
        auto_save_layout = QFormLayout(auto_save_group)
        
        # 自动保存间隔
        self.auto_save_interval_spin = QSpinBox()
        self.auto_save_interval_spin.setRange(10, 600)
        self.auto_save_interval_spin.setValue(30)
        self.auto_save_interval_spin.setSuffix(" 秒")
        auto_save_layout.addRow("自动保存配置间隔:", self.auto_save_interval_spin)
        
        # 自动检查更新
        self.auto_check_update_checkbox = QCheckBox("自动检查更新")
        auto_save_layout.addRow(self.auto_check_update_checkbox)
        
        layout.addWidget(auto_save_group)
        
        # RPC 设置
        rpc_group = QGroupBox("aria2c RPC 设置")
        rpc_layout = QFormLayout(rpc_group)
        
        # 启用 RPC 服务器
        self.enable_rpc_checkbox = QCheckBox("启用 aria2c RPC 服务器")
        rpc_layout.addRow(self.enable_rpc_checkbox)
        
        # RPC 端口
        self.rpc_port_spin = QSpinBox()
        self.rpc_port_spin.setRange(1024, 65535)
        self.rpc_port_spin.setValue(6800)
        rpc_layout.addRow("RPC 端口:", self.rpc_port_spin)
        
        # RPC 密钥
        self.rpc_secret_edit = QLineEdit()
        self.rpc_secret_edit.setPlaceholderText("留空表示无需密钥")
        self.rpc_secret_edit.setEchoMode(QLineEdit.Password)
        rpc_layout.addRow("RPC 密钥:", self.rpc_secret_edit)
        
        # 启用 WebSocket
        self.enable_websocket_checkbox = QCheckBox("启用 WebSocket 通知")
        rpc_layout.addRow(self.enable_websocket_checkbox)
        
        layout.addWidget(rpc_group)
        
        # 历史记录
        history_group = QGroupBox("历史记录")
        history_layout = QFormLayout(history_group)
        
        # 保存历史记录
        self.save_history_checkbox = QCheckBox("保存任务历史记录")
        history_layout.addRow(self.save_history_checkbox)
        
        # 最大历史记录数
        self.max_history_spin = QSpinBox()
        self.max_history_spin.setRange(10, 10000)
        self.max_history_spin.setValue(1000)
        history_layout.addRow("最大历史记录数:", self.max_history_spin)
        
        # 自动清理天数
        self.auto_cleanup_spin = QSpinBox()
        self.auto_cleanup_spin.setRange(0, 365)
        self.auto_cleanup_spin.setValue(30)
        self.auto_cleanup_spin.setSuffix(" 天 (0表示不自动清理)")
        history_layout.addRow("自动清理已完成任务:", self.auto_cleanup_spin)
        
        layout.addWidget(history_group)
        
        layout.addStretch()
        
        return widget

    # ==================== 事件处理 ====================

    def _on_browse_download_dir(self):
        """浏览下载目录"""
        directory = QFileDialog.getExistingDirectory(
            self, "选择下载目录", self.download_dir_edit.text()
        )
        if directory:
            self.download_dir_edit.setText(directory)

    def _on_proxy_enabled_toggled(self, checked: bool):
        """代理启用切换事件"""
        self._set_proxy_controls_enabled(checked)

    def _on_play_sound_toggled(self, checked: bool):
        """播放声音切换事件"""
        self.sound_file_edit.setEnabled(checked)
        self.browse_sound_button.setEnabled(checked)

    def _on_browse_sound_file(self):
        """浏览声音文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择声音文件", self.sound_file_edit.text(),
            "声音文件 (*.wav *.mp3 *.ogg)"
        )
        if file_path:
            self.sound_file_edit.setText(file_path)

    def _on_browse_log_file(self):
        """浏览日志文件"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "选择日志文件", self.log_file_edit.text(),
            "日志文件 (*.log *.txt)"
        )
        if file_path:
            self.log_file_edit.setText(file_path)

    def _on_apply(self):
        """应用按钮点击事件"""
        self._save_config()
        QMessageBox.information(self, "设置", "设置已应用。")

    def _on_restore_defaults(self):
        """恢复默认设置"""
        reply = QMessageBox.question(
            self,
            "恢复默认设置",
            "确定要恢复所有设置为默认值吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.config_manager.reset_to_defaults(save=False)
            self._load_config()
            QMessageBox.information(self, "设置", "已恢复默认设置。")

    # ==================== 工具方法 ====================

    def _set_proxy_controls_enabled(self, enabled: bool):
        """设置代理相关控件启用状态"""
        self.proxy_type_combo.setEnabled(enabled)
        self.proxy_host_edit.setEnabled(enabled)
        self.proxy_port_edit.setEnabled(enabled)
        self.proxy_user_edit.setEnabled(enabled)
        self.proxy_pass_edit.setEnabled(enabled)

    def _load_config(self):
        """加载配置到UI"""
        # 下载设置
        self.download_dir_edit.setText(
            self.config_manager.get("download.directory", "")
        )
        self.max_concurrent_spin.setValue(
            self.config_manager.get("download.max_concurrent_downloads", 5)
        )
        self.max_connections_spin.setValue(
            self.config_manager.get("download.max_connection_per_server", 16)
        )
        self.split_spin.setValue(
            self.config_manager.get("download.split", 5)
        )
        
        min_split_size = self.config_manager.get("download.min_split_size", "20M")
        index = self.min_split_size_combo.findText(min_split_size)
        if index >= 0:
            self.min_split_size_combo.setCurrentIndex(index)
        
        self.continue_checkbox.setChecked(
            self.config_manager.get("download.continue", True)
        )
        self.always_resume_checkbox.setChecked(
            self.config_manager.get("download.always_resume", True)
        )
        
        # 网络设置
        self.download_limit_spin.setValue(
            self.config_manager.get("network.max_download_limit", 0)
        )
        self.upload_limit_spin.setValue(
            self.config_manager.get("network.max_upload_limit", 0)
        )
        self.timeout_spin.setValue(
            self.config_manager.get("network.timeout", 60)
        )
        self.retry_count_spin.setValue(
            self.config_manager.get("network.retry_count", 5)
        )
        
        # 代理设置
        proxy_config = self.config_manager.get("network.proxy", {})
        proxy_enabled = proxy_config.get("enabled", False)
        self.proxy_enabled_checkbox.setChecked(proxy_enabled)
        self._set_proxy_controls_enabled(proxy_enabled)
        
        proxy_type = proxy_config.get("type", "http")
        index = self.proxy_type_combo.findText(proxy_type.upper())
        if index >= 0:
            self.proxy_type_combo.setCurrentIndex(index)
        
        self.proxy_host_edit.setText(proxy_config.get("host", ""))
        self.proxy_port_edit.setText(str(proxy_config.get("port", "")))
        self.proxy_user_edit.setText(proxy_config.get("username", ""))
        self.proxy_pass_edit.setText(proxy_config.get("password", ""))
        
        # 界面设置
        ui_config = self.config_manager.get("ui", {})
        
        theme = ui_config.get("theme", "system")
        theme_map = {"system": "系统默认", "light": "浅色", "dark": "深色"}
        self.theme_combo.setCurrentText(theme_map.get(theme, "系统默认"))
        
        language = ui_config.get("language", "zh_CN")
        language_map = {"zh_CN": "简体中文", "en_US": "English"}
        self.language_combo.setCurrentText(language_map.get(language, "简体中文"))
        
        self.font_size_spin.setValue(ui_config.get("font_size", 12))
        
        speed_unit = ui_config.get("speed_unit", "auto")
        self.speed_unit_combo.setCurrentText(
            "自动" if speed_unit == "auto" else speed_unit.upper()
        )
        
        self.auto_hide_completed_checkbox.setChecked(
            ui_config.get("auto_hide_completed", 0) > 0
        )
        self.auto_hide_time_spin.setValue(
            ui_config.get("auto_hide_completed", 0)
        )
        self.start_minimized_checkbox.setChecked(
            ui_config.get("start_minimized", False)
        )
        self.close_to_tray_checkbox.setChecked(
            ui_config.get("close_to_tray", False)
        )
        
        # 通知设置
        notification_config = self.config_manager.get("notifications", {})
        self.download_complete_checkbox.setChecked(
            notification_config.get("download_complete", True)
        )
        self.download_failed_checkbox.setChecked(
            notification_config.get("download_failed", True)
        )
        self.all_tasks_complete_checkbox.setChecked(
            notification_config.get("all_tasks_complete", True)
        )
        
        play_sound = notification_config.get("play_sound", False)
        self.play_sound_checkbox.setChecked(play_sound)
        self._on_play_sound_toggled(play_sound)
        self.sound_file_edit.setText(notification_config.get("sound_file", ""))
        
        # 高级设置
        advanced_config = self.config_manager.get("advanced", {})
        
        log_level = advanced_config.get("log_level", "INFO")
        self.log_level_combo.setCurrentText(log_level)
        
        self.log_file_edit.setText(advanced_config.get("log_file", ""))
        self.auto_save_interval_spin.setValue(
            advanced_config.get("auto_save_interval", 30)
        )
        self.auto_check_update_checkbox.setChecked(
            advanced_config.get("auto_check_update", True)
        )
        
        self.enable_rpc_checkbox.setChecked(
            advanced_config.get("enable_rpc_server", True)
        )
        self.rpc_port_spin.setValue(
            advanced_config.get("rpc_port", 6800)
        )
        self.rpc_secret_edit.setText(
            advanced_config.get("rpc_secret", "")
        )
        self.enable_websocket_checkbox.setChecked(
            advanced_config.get("enable_websocket", True)
        )
        
        # 历史记录
        history_config = self.config_manager.get("history", {})
        self.save_history_checkbox.setChecked(
            history_config.get("save_history", True)
        )
        self.max_history_spin.setValue(
            history_config.get("max_history_items", 1000)
        )
        self.auto_cleanup_spin.setValue(
            history_config.get("auto_cleanup_days", 30)
        )

    def _save_config(self):
        """保存UI配置到配置文件"""
        # 下载设置
        self.config_manager.set("download.directory", self.download_dir_edit.text())
        self.config_manager.set("download.max_concurrent_downloads", self.max_concurrent_spin.value())
        self.config_manager.set("download.max_connection_per_server", self.max_connections_spin.value())
        self.config_manager.set("download.split", self.split_spin.value())
        self.config_manager.set("download.min_split_size", self.min_split_size_combo.currentText())
        self.config_manager.set("download.continue", self.continue_checkbox.isChecked())
        self.config_manager.set("download.always_resume", self.always_resume_checkbox.isChecked())
        
        # 网络设置
        self.config_manager.set("network.max_download_limit", self.download_limit_spin.value())
        self.config_manager.set("network.max_upload_limit", self.upload_limit_spin.value())
        self.config_manager.set("network.timeout", self.timeout_spin.value())
        self.config_manager.set("network.retry_count", self.retry_count_spin.value())
        
        # 代理设置
        proxy_config = {
            "enabled": self.proxy_enabled_checkbox.isChecked(),
            "type": self.proxy_type_combo.currentText().lower(),
            "host": self.proxy_host_edit.text(),
            "port": int(self.proxy_port_edit.text()) if self.proxy_port_edit.text().isdigit() else 0,
            "username": self.proxy_user_edit.text(),
            "password": self.proxy_pass_edit.text(),
        }
        self.config_manager.set("network.proxy", proxy_config)
        
        # 界面设置
        theme_map = {"系统默认": "system", "浅色": "light", "深色": "dark"}
        language_map = {"简体中文": "zh_CN", "English": "en_US"}
        
        ui_config = {
            "theme": theme_map.get(self.theme_combo.currentText(), "system"),
            "language": language_map.get(self.language_combo.currentText(), "zh_CN"),
            "font_size": self.font_size_spin.value(),
            "speed_unit": "auto" if self.speed_unit_combo.currentText() == "自动"
                         else self.speed_unit_combo.currentText().lower(),
            "auto_hide_completed": self.auto_hide_time_spin.value() if self.auto_hide_completed_checkbox.isChecked() else 0,
            "start_minimized": self.start_minimized_checkbox.isChecked(),
            "close_to_tray": self.close_to_tray_checkbox.isChecked(),
        }
        self.config_manager.set("ui", ui_config)
        
        # 通知设置
        notification_config = {
            "download_complete": self.download_complete_checkbox.isChecked(),
            "download_failed": self.download_failed_checkbox.isChecked(),
            "all_tasks_complete": self.all_tasks_complete_checkbox.isChecked(),
            "play_sound": self.play_sound_checkbox.isChecked(),
            "sound_file": self.sound_file_edit.text(),
        }
        self.config_manager.set("notifications", notification_config)
        
        # 高级设置
        advanced_config = {
            "log_level": self.log_level_combo.currentText(),
            "log_file": self.log_file_edit.text(),
            "auto_save_interval": self.auto_save_interval_spin.value(),
            "auto_check_update": self.auto_check_update_checkbox.isChecked(),
            "enable_rpc_server": self.enable_rpc_checkbox.isChecked(),
            "rpc_port": self.rpc_port_spin.value(),
            "rpc_secret": self.rpc_secret_edit.text(),
            "enable_websocket": self.enable_websocket_checkbox.isChecked(),
        }
        self.config_manager.set("advanced", advanced_config)
        
        # 历史记录
        history_config = {
            "save_history": self.save_history_checkbox.isChecked(),
            "max_history_items": self.max_history_spin.value(),
            "auto_cleanup_days": self.auto_cleanup_spin.value(),
        }
        self.config_manager.set("history", history_config)
        
        # 保存配置
        self.config_manager.save()
        
        # 保存 aria2c 配置文件
        self.config_manager.save_aria2_config()

    # ==================== 对话框事件 ====================

    def accept(self):
        """接受对话框"""
        self._save_config()
        super().accept()

    def reject(self):
        """拒绝对话框"""
        # 检查是否有未保存的更改
        # 这里可以添加检查逻辑，暂时直接关闭
        super().reject()


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication
    
    logging.basicConfig(level=logging.INFO)
    
    app = QApplication(sys.argv)
    
    config_manager = ConfigManager()
    dialog = SettingsDialog(config_manager)
    
    if dialog.exec_() == QDialog.Accepted:
        print("设置已保存")
    else:
        print("设置取消")
    
    sys.exit(0)
