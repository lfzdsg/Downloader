"""
添加任务对话框
用于添加新的下载任务
"""

import logging
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QTextCursor, QClipboard
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QGroupBox, QFormLayout, QLineEdit, QCheckBox,
    QSpinBox, QComboBox, QFileDialog, QMessageBox, QTabWidget,
    QWidget, QApplication,
)

logger = logging.getLogger(__name__)


class AddTaskDialog(QDialog):
    """添加任务对话框"""
    
    def __init__(self, parent=None):
        """初始化对话框"""
        super().__init__(parent)
        
        self.setWindowTitle("添加下载任务")
        self.setModal(True)
        self.resize(600, 500)
        
        # 数据
        self.urls: List[str] = []
        self.options: Dict[str, Any] = {}
        
        # 初始化UI
        self._init_ui()
        
        # 尝试从剪贴板获取URL
        self._load_from_clipboard()
        
        logger.debug("添加任务对话框初始化完成")

    def _init_ui(self):
        """初始化用户界面"""
        layout = QVBoxLayout(self)
        
        # 创建标签页
        tab_widget = QTabWidget()
        
        # 基本设置标签页
        basic_tab = self._create_basic_tab()
        tab_widget.addTab(basic_tab, "基本设置")
        
        # 高级设置标签页
        advanced_tab = self._create_advanced_tab()
        tab_widget.addTab(advanced_tab, "高级设置")
        
        layout.addWidget(tab_widget)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.paste_button = QPushButton("从剪贴板粘贴")
        self.paste_button.clicked.connect(self._on_paste_from_clipboard)
        button_layout.addWidget(self.paste_button)
        
        button_layout.addStretch()
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        
        self.ok_button = QPushButton("开始下载")
        self.ok_button.clicked.connect(self._on_ok)
        self.ok_button.setDefault(True)
        button_layout.addWidget(self.ok_button)
        
        layout.addLayout(button_layout)

    def _create_basic_tab(self) -> QWidget:
        """创建基本设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # URL输入区域
        url_group = QGroupBox("下载链接")
        url_layout = QVBoxLayout(url_group)
        
        url_label = QLabel("请输入下载链接（每行一个链接）:")
        url_layout.addWidget(url_label)
        
        self.url_text = QTextEdit()
        self.url_text.setPlaceholderText("例如:\nhttp://example.com/file1.zip\nhttp://example.com/file2.zip")
        self.url_text.setAcceptRichText(False)
        self.url_text.textChanged.connect(self._on_urls_changed)
        url_layout.addWidget(self.url_text)
        
        url_count_layout = QHBoxLayout()
        url_count_layout.addWidget(QLabel("链接数量:"))
        self.url_count_label = QLabel("0")
        url_count_layout.addWidget(self.url_count_label)
        url_count_layout.addStretch()
        url_layout.addLayout(url_count_layout)
        
        layout.addWidget(url_group)
        
        # 下载设置
        settings_group = QGroupBox("下载设置")
        settings_layout = QFormLayout(settings_group)
        
        # 下载目录
        dir_layout = QHBoxLayout()
        self.dir_edit = QLineEdit()
        self.dir_edit.setPlaceholderText("默认下载目录")
        dir_layout.addWidget(self.dir_edit)
        
        self.dir_button = QPushButton("浏览...")
        self.dir_button.clicked.connect(self._on_browse_directory)
        dir_layout.addWidget(self.dir_button)
        
        settings_layout.addRow("下载目录:", dir_layout)
        
        # 文件名
        self.filename_edit = QLineEdit()
        self.filename_edit.setPlaceholderText("自动从URL获取文件名")
        settings_layout.addRow("文件名:", self.filename_edit)
        
        # 引用页
        self.referer_edit = QLineEdit()
        self.referer_edit.setPlaceholderText("可选")
        settings_layout.addRow("引用页(Referer):", self.referer_edit)
        
        # 用户代理
        self.user_agent_edit = QLineEdit()
        self.user_agent_edit.setPlaceholderText("使用默认用户代理")
        settings_layout.addRow("用户代理:", self.user_agent_edit)
        
        # Cookie
        self.cookie_edit = QLineEdit()
        self.cookie_edit.setPlaceholderText("可选")
        settings_layout.addRow("Cookie:", self.cookie_edit)
        
        layout.addWidget(settings_group)
        
        layout.addStretch()
        
        return widget

    def _create_advanced_tab(self) -> QWidget:
        """创建高级设置标签页"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # 连接设置
        connection_group = QGroupBox("连接设置")
        connection_layout = QFormLayout(connection_group)
        
        # 最大连接数
        self.max_connections_spin = QSpinBox()
        self.max_connections_spin.setRange(1, 64)
        self.max_connections_spin.setValue(16)
        connection_layout.addRow("最大连接数:", self.max_connections_spin)
        
        # 分片数量
        self.split_spin = QSpinBox()
        self.split_spin.setRange(1, 20)
        self.split_spin.setValue(5)
        connection_layout.addRow("分片数量:", self.split_spin)
        
        # 最小分片大小
        self.min_split_size_combo = QComboBox()
        self.min_split_size_combo.addItems(["1M", "5M", "10M", "20M", "50M", "100M"])
        self.min_split_size_combo.setCurrentText("20M")
        connection_layout.addRow("最小分片大小:", self.min_split_size_combo)
        
        layout.addWidget(connection_group)
        
        # 代理设置
        proxy_group = QGroupBox("代理设置")
        proxy_layout = QFormLayout(proxy_group)
        
        # 启用代理
        self.proxy_checkbox = QCheckBox("启用代理")
        self.proxy_checkbox.toggled.connect(self._on_proxy_toggled)
        proxy_layout.addRow(self.proxy_checkbox)
        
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
        
        # 初始禁用代理设置
        self._set_proxy_enabled(False)
        
        layout.addWidget(proxy_group)
        
        # 其他设置
        other_group = QGroupBox("其他设置")
        other_layout = QFormLayout(other_group)
        
        # 继续下载
        self.continue_checkbox = QCheckBox("继续下载已存在的文件")
        self.continue_checkbox.setChecked(True)
        other_layout.addRow(self.continue_checkbox)
        
        # 允许覆盖
        self.allow_overwrite_checkbox = QCheckBox("允许覆盖文件")
        other_layout.addRow(self.allow_overwrite_checkbox)
        
        # 自动重命名
        self.auto_rename_checkbox = QCheckBox("自动重命名文件")
        self.auto_rename_checkbox.setChecked(True)
        other_layout.addRow(self.auto_rename_checkbox)
        
        layout.addWidget(other_group)
        
        layout.addStretch()
        
        return widget

    def _set_proxy_enabled(self, enabled: bool):
        """设置代理相关控件启用状态"""
        self.proxy_type_combo.setEnabled(enabled)
        self.proxy_host_edit.setEnabled(enabled)
        self.proxy_port_edit.setEnabled(enabled)
        self.proxy_user_edit.setEnabled(enabled)
        self.proxy_pass_edit.setEnabled(enabled)

    # ==================== 事件处理 ====================

    def _on_urls_changed(self):
        """URL文本改变事件"""
        text = self.url_text.toPlainText().strip()
        urls = [url.strip() for url in text.split('\n') if url.strip()]
        self.url_count_label.setText(str(len(urls)))
        
        # 如果只有一个URL，尝试自动提取文件名
        if len(urls) == 1 and not self.filename_edit.text():
            url = urls[0]
            filename = self._extract_filename_from_url(url)
            if filename:
                self.filename_edit.setText(filename)

    def _on_browse_directory(self):
        """浏览目录"""
        directory = QFileDialog.getExistingDirectory(
            self, "选择下载目录", self.dir_edit.text()
        )
        if directory:
            self.dir_edit.setText(directory)

    def _on_proxy_toggled(self, checked: bool):
        """代理复选框切换事件"""
        self._set_proxy_enabled(checked)

    def _on_paste_from_clipboard(self):
        """从剪贴板粘贴"""
        self._load_from_clipboard()

    def _on_ok(self):
        """确定按钮点击事件"""
        # 验证输入
        if not self._validate_inputs():
            return
        
        # 收集数据
        self._collect_data()
        
        # 接受对话框
        self.accept()

    # ==================== 工具方法 ====================

    def _load_from_clipboard(self):
        """从剪贴板加载URL"""
        clipboard = QApplication.clipboard()
        text = clipboard.text().strip()
        
        if text:
            # 检查是否是URL
            urls = self._extract_urls_from_text(text)
            if urls:
                self.url_text.setPlainText('\n'.join(urls))
                QMessageBox.information(
                    self,
                    "剪贴板检测",
                    f"从剪贴板检测到 {len(urls)} 个URL，已自动填充。"
                )
            else:
                # 如果不是URL，直接粘贴
                self.url_text.setPlainText(text)

    def _extract_urls_from_text(self, text: str) -> List[str]:
        """从文本中提取URL"""
        # 简单的URL正则表达式
        url_pattern = re.compile(
            r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[/\w .?=&%-]*'
        )
        
        urls = url_pattern.findall(text)
        
        # 过滤掉明显不是下载链接的URL
        filtered_urls = []
        for url in urls:
            # 检查URL是否包含常见文件扩展名
            parsed = urlparse(url)
            path = parsed.path.lower()
            
            # 常见文件扩展名
            file_extensions = [
                '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2',
                '.exe', '.msi', '.dmg', '.pkg',
                '.mp3', '.mp4', '.avi', '.mkv', '.flv', '.mov',
                '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
                '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff',
                '.iso', '.img', '.bin',
            ]
            
            if any(path.endswith(ext) for ext in file_extensions):
                filtered_urls.append(url)
            elif 'download' in path or 'file' in path:
                filtered_urls.append(url)
        
        return filtered_urls

    def _extract_filename_from_url(self, url: str) -> Optional[str]:
        """从URL提取文件名"""
        try:
            parsed = urlparse(url)
            path = parsed.path
            
            if not path:
                return None
            
            # 获取路径的最后一部分
            filename = path.split('/')[-1]
            
            # 解码URL编码
            import urllib.parse
            filename = urllib.parse.unquote(filename)
            
            # 如果文件名为空或太短，返回None
            if not filename or len(filename) < 3:
                return None
            
            return filename
            
        except Exception:
            return None

    def _validate_inputs(self) -> bool:
        """验证输入"""
        # 获取URL
        text = self.url_text.toPlainText().strip()
        urls = [url.strip() for url in text.split('\n') if url.strip()]
        
        if not urls:
            QMessageBox.warning(self, "输入错误", "请输入至少一个下载链接。")
            self.url_text.setFocus()
            return False
        
        # 验证URL格式
        invalid_urls = []
        for url in urls:
            if not self._is_valid_url(url):
                invalid_urls.append(url)
        
        if invalid_urls:
            QMessageBox.warning(
                self,
                "URL格式错误",
                f"以下URL格式不正确:\n\n" + "\n".join(invalid_urls[:5]) + 
                ("\n..." if len(invalid_urls) > 5 else "")
            )
            return False
        
        # 验证代理设置
        if self.proxy_checkbox.isChecked():
            host = self.proxy_host_edit.text().strip()
            port = self.proxy_port_edit.text().strip()
            
            if not host:
                QMessageBox.warning(self, "代理设置错误", "请输入代理主机地址。")
                self.proxy_host_edit.setFocus()
                return False
            
            if not port or not port.isdigit():
                QMessageBox.warning(self, "代理设置错误", "请输入有效的代理端口号。")
                self.proxy_port_edit.setFocus()
                return False
        
        return True

    def _is_valid_url(self, url: str) -> bool:
        """检查URL是否有效"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    def _collect_data(self):
        """收集数据"""
        # 获取URL
        text = self.url_text.toPlainText().strip()
        self.urls = [url.strip() for url in text.split('\n') if url.strip()]
        
        # 构建选项字典
        self.options = {}
        
        # 基本选项
        if self.dir_edit.text().strip():
            self.options["dir"] = self.dir_edit.text().strip()
        
        if self.filename_edit.text().strip():
            self.options["out"] = self.filename_edit.text().strip()
        
        if self.referer_edit.text().strip():
            self.options["referer"] = self.referer_edit.text().strip()
        
        if self.user_agent_edit.text().strip():
            self.options["user-agent"] = self.user_agent_edit.text().strip()
        
        if self.cookie_edit.text().strip():
            self.options["header"] = f"Cookie: {self.cookie_edit.text().strip()}"
        
        # 连接选项
        self.options["max-connection-per-server"] = str(self.max_connections_spin.value())
        self.options["split"] = str(self.split_spin.value())
        self.options["min-split-size"] = self.min_split_size_combo.currentText()
        
        # 代理选项
        if self.proxy_checkbox.isChecked():
            proxy_type = self.proxy_type_combo.currentText().lower()
            proxy_host = self.proxy_host_edit.text().strip()
            proxy_port = self.proxy_port_edit.text().strip()
            proxy_user = self.proxy_user_edit.text().strip()
            proxy_pass = self.proxy_pass_edit.text().strip()
            
            if proxy_user and proxy_pass:
                self.options["all-proxy"] = f"{proxy_type}://{proxy_user}:{proxy_pass}@{proxy_host}:{proxy_port}"
            else:
                self.options["all-proxy"] = f"{proxy_type}://{proxy_host}:{proxy_port}"
        
        # 其他选项
        if self.continue_checkbox.isChecked():
            self.options["continue"] = "true"
        
        if self.allow_overwrite_checkbox.isChecked():
            self.options["allow-overwrite"] = "true"
        
        if self.auto_rename_checkbox.isChecked():
            self.options["auto-file-renaming"] = "true"

    # ==================== 公共方法 ====================

    def get_urls(self) -> List[str]:
        """获取URL列表"""
        return self.urls

    def get_options(self) -> Dict[str, Any]:
        """获取下载选项"""
        return self.options

    def get_directory(self) -> str:
        """获取下载目录"""
        return self.dir_edit.text().strip()

    def set_directory(self, directory: str):
        """设置下载目录"""
        self.dir_edit.setText(directory)

    def set_urls(self, urls: List[str]):
        """设置URL列表"""
        self.url_text.setPlainText('\n'.join(urls))


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication
    
    logging.basicConfig(level=logging.INFO)
    
    app = QApplication(sys.argv)
    
    dialog = AddTaskDialog()
    dialog.set_directory("/tmp/test_downloads")
    dialog.set_urls([
        "http://example.com/file1.zip",
        "http://example.com/file2.zip",
    ])
    
    if dialog.exec_() == QDialog.Accepted:
        print("URLs:", dialog.get_urls())
        print("Options:", dialog.get_options())
    else:
        print("对话框取消")
    
    sys.exit(0)