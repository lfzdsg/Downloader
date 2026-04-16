"""
资源管理器模块
管理图标、样式表等资源文件
"""

import logging
import os
from pathlib import Path
from typing import Optional, Dict, Any

from PyQt5.QtCore import QFile, QTextStream, QIODevice
from PyQt5.QtGui import QIcon, QPixmap, QFontDatabase
from PyQt5.QtWidgets import QApplication

logger = logging.getLogger(__name__)


class Resources:
    """资源管理器"""
    
    def __init__(self, resources_dir: Optional[str] = None):
        """
        初始化资源管理器
        
        Args:
            resources_dir: 资源目录路径（默认：项目内的resources目录）
        """
        # 确定资源目录
        if resources_dir:
            self.resources_dir = Path(resources_dir)
        else:
            # 尝试从不同位置查找资源目录
            possible_paths = [
                Path(__file__).parent.parent.parent / "resources",
                Path(__file__).parent.parent / "resources",
                Path.cwd() / "resources",
            ]
            
            for path in possible_paths:
                if path.exists():
                    self.resources_dir = path
                    break
            else:
                # 创建默认资源目录
                self.resources_dir = Path(__file__).parent.parent.parent / "resources"
                self.resources_dir.mkdir(exist_ok=True)
        
        # 确保子目录存在
        self._ensure_directories()
        
        # 图标缓存
        self._icon_cache: Dict[str, QIcon] = {}
        
        # 样式表缓存
        self._style_sheet_cache: Dict[str, str] = {}
        
        logger.info(f"资源管理器初始化完成，资源目录: {self.resources_dir}")

    def _ensure_directories(self):
        """确保必要的目录存在"""
        directories = ["icons", "styles", "translations", "fonts"]
        
        for dir_name in directories:
            dir_path = self.resources_dir / dir_name
            dir_path.mkdir(exist_ok=True)

    # ==================== 图标管理 ====================

    def get_icon(self, name: str) -> Optional[QIcon]:
        """
        获取图标
        
        Args:
            name: 图标名称（不带扩展名）
            
        Returns:
            Optional[QIcon]: 图标对象，找不到时返回None
        """
        # 检查缓存
        if name in self._icon_cache:
            return self._icon_cache[name]
        
        # 支持的图标格式
        extensions = [".png", ".ico", ".svg", ".jpg", ".jpeg"]
        
        # 查找图标文件
        icon_path = None
        for ext in extensions:
            path = self.resources_dir / "icons" / f"{name}{ext}"
            if path.exists():
                icon_path = path
                break
        
        if not icon_path:
            # 尝试在系统图标中查找
            system_icon = self._get_system_icon(name)
            if system_icon:
                self._icon_cache[name] = system_icon
                return system_icon
            
            logger.warning(f"图标未找到: {name}")
            return None
        
        # 加载图标
        try:
            icon = QIcon(str(icon_path))
            self._icon_cache[name] = icon
            return icon
        except Exception as e:
            logger.error(f"加载图标失败 {icon_path}: {e}")
            return None

    def _get_system_icon(self, name: str) -> Optional[QIcon]:
        """获取系统图标"""
        from PyQt5.QtWidgets import QStyle
        
        style = QApplication.style()
        
        icon_map = {
            "app": QStyle.SP_ComputerIcon,
            "add": QStyle.SP_FileDialogNewFolder,
            "pause": QStyle.SP_MediaPause,
            "resume": QStyle.SP_MediaPlay,
            "remove": QStyle.SP_TrashIcon,
            "clear": QStyle.SP_DialogResetButton,
            "settings": QStyle.SP_FileDialogDetailedView,
            "about": QStyle.SP_MessageBoxInformation,
            "tray": QStyle.SP_ComputerIcon,
            "folder": QStyle.SP_DirIcon,
            "file": QStyle.SP_FileIcon,
            "download": QStyle.SP_ArrowDown,
            "upload": QStyle.SP_ArrowUp,
            "refresh": QStyle.SP_BrowserReload,
            "stop": QStyle.SP_MediaStop,
            "info": QStyle.SP_MessageBoxInformation,
            "warning": QStyle.SP_MessageBoxWarning,
            "error": QStyle.SP_MessageBoxCritical,
            "question": QStyle.SP_MessageBoxQuestion,
        }
        
        if name in icon_map:
            return style.standardIcon(icon_map[name])
        
        return None

    def set_icon(self, name: str, icon: QIcon):
        """
        设置图标到缓存
        
        Args:
            name: 图标名称
            icon: 图标对象
        """
        self._icon_cache[name] = icon

    def load_icon_from_file(self, file_path: str, name: Optional[str] = None) -> Optional[QIcon]:
        """
        从文件加载图标
        
        Args:
            file_path: 图标文件路径
            name: 缓存名称（可选）
            
        Returns:
            Optional[QIcon]: 图标对象
        """
        try:
            icon = QIcon(file_path)
            
            if name:
                self._icon_cache[name] = icon
            
            return icon
        except Exception as e:
            logger.error(f"从文件加载图标失败 {file_path}: {e}")
            return None

    # ==================== 样式表管理 ====================

    def get_style_sheet(self, name: str = "default") -> Optional[str]:
        """
        获取样式表
        
        Args:
            name: 样式表名称（不带扩展名）
            
        Returns:
            Optional[str]: 样式表内容，找不到时返回None
        """
        # 检查缓存
        if name in self._style_sheet_cache:
            return self._style_sheet_cache[name]
        
        # 查找样式表文件
        style_path = self.resources_dir / "styles" / f"{name}.qss"
        
        if not style_path.exists():
            # 尝试其他位置
            style_path = self.resources_dir / "styles" / f"{name}.css"
            
            if not style_path.exists():
                if name in {"default", "dark"}:
                    self.create_default_resources()
                    style_path = self.resources_dir / "styles" / f"{name}.qss"
                    if style_path.exists():
                        return self.get_style_sheet(name)
                logger.warning(f"样式表未找到: {name}")
                return None
        
        # 加载样式表
        try:
            file = QFile(str(style_path))
            if not file.open(QIODevice.ReadOnly | QIODevice.Text):
                logger.error(f"无法打开样式表文件: {style_path}")
                return None
            
            stream = QTextStream(file)
            style_sheet = stream.readAll()
            file.close()
            
            self._style_sheet_cache[name] = style_sheet
            return style_sheet
            
        except Exception as e:
            logger.error(f"加载样式表失败 {style_path}: {e}")
            return None

    def set_style_sheet(self, name: str, content: str):
        """
        设置样式表到缓存
        
        Args:
            name: 样式表名称
            content: 样式表内容
        """
        self._style_sheet_cache[name] = content

    def save_style_sheet(self, name: str, content: str) -> bool:
        """
        保存样式表到文件
        
        Args:
            name: 样式表名称
            content: 样式表内容
            
        Returns:
            bool: 保存是否成功
        """
        try:
            style_path = self.resources_dir / "styles" / f"{name}.qss"
            style_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(style_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 更新缓存
            self._style_sheet_cache[name] = content
            
            logger.info(f"样式表已保存: {style_path}")
            return True
            
        except Exception as e:
            logger.error(f"保存样式表失败 {name}: {e}")
            return False

    # ==================== 字体管理 ====================

    def load_font(self, font_file: str) -> bool:
        """
        加载字体文件
        
        Args:
            font_file: 字体文件名（在fonts目录中）
            
        Returns:
            bool: 加载是否成功
        """
        font_path = self.resources_dir / "fonts" / font_file
        
        if not font_path.exists():
            logger.error(f"字体文件未找到: {font_path}")
            return False
        
        try:
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id < 0:
                logger.error(f"加载字体失败: {font_path}")
                return False
            
            logger.info(f"字体加载成功: {font_path}")
            return True
            
        except Exception as e:
            logger.error(f"加载字体失败 {font_path}: {e}")
            return False

    def get_font_families(self) -> list:
        """获取已加载的字体家族列表"""
        return QFontDatabase.families()

    # ==================== 图片管理 ====================

    def get_pixmap(self, name: str) -> Optional[QPixmap]:
        """
        获取图片
        
        Args:
            name: 图片名称（不带扩展名）
            
        Returns:
            Optional[QPixmap]: 图片对象，找不到时返回None
        """
        # 支持的图片格式
        extensions = [".png", ".jpg", ".jpeg", ".bmp", ".gif", ".svg"]
        
        # 查找图片文件
        for ext in extensions:
            path = self.resources_dir / "icons" / f"{name}{ext}"
            if path.exists():
                try:
                    return QPixmap(str(path))
                except Exception as e:
                    logger.error(f"加载图片失败 {path}: {e}")
                    return None
        
        logger.warning(f"图片未找到: {name}")
        return None

    # ==================== 翻译管理 ====================

    def get_translation_file(self, language: str) -> Optional[str]:
        """
        获取翻译文件路径
        
        Args:
            language: 语言代码（如：zh_CN, en_US）
            
        Returns:
            Optional[str]: 翻译文件路径，找不到时返回None
        """
        translation_path = self.resources_dir / "translations" / f"{language}.qm"
        
        if translation_path.exists():
            return str(translation_path)
        
        # 尝试其他扩展名
        translation_path = self.resources_dir / "translations" / f"{language}.ts"
        if translation_path.exists():
            return str(translation_path)
        
        return None

    # ==================== 工具方法 ====================

    def get_resource_path(self, *path_parts: str) -> Path:
        """
        获取资源路径
        
        Args:
            *path_parts: 路径部分
            
        Returns:
            Path: 资源路径
        """
        return self.resources_dir.joinpath(*path_parts)

    def resource_exists(self, *path_parts: str) -> bool:
        """
        检查资源是否存在
        
        Args:
            *path_parts: 路径部分
            
        Returns:
            bool: 资源是否存在
        """
        path = self.get_resource_path(*path_parts)
        return path.exists()

    def clear_cache(self):
        """清空缓存"""
        self._icon_cache.clear()
        self._style_sheet_cache.clear()
        logger.info("资源缓存已清空")

    # ==================== 默认资源 ====================

    def create_default_resources(self):
        """创建默认资源"""
        # 创建默认样式表
        default_style = """
/* aria2_downloader 默认样式表 */

QMainWindow {
    background-color: #f0f0f0;
}

QToolBar {
    background-color: #e0e0e0;
    border-bottom: 1px solid #cccccc;
    spacing: 5px;
    padding: 3px;
}

QToolBar QPushButton {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    border-radius: 3px;
    padding: 5px 10px;
    min-height: 24px;
}

QToolBar QPushButton:hover {
    background-color: #e8e8e8;
    border-color: #aaaaaa;
}

QToolBar QPushButton:pressed {
    background-color: #d0d0d0;
}

QStatusBar {
    background-color: #e0e0e0;
    border-top: 1px solid #cccccc;
}

QTableWidget {
    background-color: white;
    alternate-background-color: #f8f8f8;
    gridline-color: #e0e0e0;
    selection-background-color: #d0e0ff;
    selection-color: black;
}

QTableWidget::item {
    padding: 3px;
}

QHeaderView::section {
    background-color: #e8e8e8;
    padding: 5px;
    border: 1px solid #d0d0d0;
    font-weight: bold;
}

QGroupBox {
    font-weight: bold;
    border: 1px solid #cccccc;
    border-radius: 5px;
    margin-top: 10px;
    padding-top: 10px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
}

QProgressBar {
    border: 1px solid #cccccc;
    border-radius: 3px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #4caf50;
    border-radius: 2px;
}

QDialog {
    background-color: #f0f0f0;
}

QLineEdit, QTextEdit, QComboBox, QSpinBox {
    background-color: white;
    border: 1px solid #cccccc;
    border-radius: 3px;
    padding: 3px;
}

QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #4caf50;
}

QPushButton {
    background-color: #4caf50;
    color: white;
    border: none;
    border-radius: 3px;
    padding: 8px 16px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #45a049;
}

QPushButton:pressed {
    background-color: #3d8b40;
}

QPushButton:disabled {
    background-color: #cccccc;
    color: #888888;
}

QCheckBox {
    spacing: 5px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
}

QTabWidget::pane {
    border: 1px solid #cccccc;
    background-color: white;
}

QTabBar::tab {
    background-color: #e0e0e0;
    border: 1px solid #cccccc;
    border-bottom: none;
    padding: 8px 16px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background-color: white;
    border-bottom-color: white;
}

QTabBar::tab:hover {
    background-color: #f0f0f0;
}

QMenuBar {
    background-color: #e8e8e8;
    border-bottom: 1px solid #cccccc;
}

QMenuBar::item {
    padding: 5px 10px;
}

QMenuBar::item:selected {
    background-color: #d0d0d0;
}

QMenu {
    background-color: white;
    border: 1px solid #cccccc;
}

QMenu::item {
    padding: 5px 20px 5px 10px;
}

QMenu::item:selected {
    background-color: #d0e0ff;
}

QMenu::separator {
    height: 1px;
    background-color: #e0e0e0;
    margin: 5px 0;
}
"""
        
        # 保存默认样式表
        self.save_style_sheet("default", default_style)
        
        # 创建深色主题样式表
        dark_style = """
/* aria2_downloader 深色主题样式表 */

QMainWindow {
    background-color: #2b2b2b;
    color: #e0e0e0;
}

QToolBar {
    background-color: #3c3c3c;
    border-bottom: 1px solid #555555;
}

QToolBar QPushButton {
    background-color: #4a4a4a;
    border: 1px solid #666666;
    color: #e0e0e0;
}

QToolBar QPushButton:hover {
    background-color: #5a5a5a;
    border-color: #777777;
}

QStatusBar {
    background-color: #3c3c3c;
    border-top: 1px solid #555555;
}

QTableWidget {
    background-color: #3c3c3c;
    alternate-background-color: #444444;
    gridline-color: #555555;
    color: #e0e0e0;
    selection-background-color: #2a5caa;
    selection-color: white;
}

QHeaderView::section {
    background-color: #4a4a4a;
    border: 1px solid #555555;
    color: #e0e0e0;
}

QGroupBox {
    border: 1px solid #555555;
    color: #e0e0e0;
}

QProgressBar {
    border: 1px solid #555555;
    color: #e0e0e0;
}

QProgressBar::chunk {
    background-color: #4caf50;
}

QDialog {
    background-color: #2b2b2b;
    color: #e0e0e0;
}

QLineEdit, QTextEdit, QComboBox, QSpinBox {
    background-color: #4a4a4a;
    border: 1px solid #666666;
    color: #e0e0e0;
}

QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #4caf50;
}

QPushButton {
    background-color: #4caf50;
    color: white;
    border: none;
    border-radius: 3px;
    padding: 8px 16px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #45a049;
}

QPushButton:pressed {
    background-color: #3d8b40;
}

QPushButton:disabled {
    background-color: #666666;
    color: #888888;
}

QCheckBox {
    spacing: 5px;
    color: #e0e0e0;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
}

QTabWidget::pane {
    border: 1px solid #555555;
    background-color: #3c3c3c;
}

QTabBar::tab {
    background-color: #4a4a4a;
    border: 1px solid #555555;
    border-bottom: none;
    padding: 8px 16px;
    margin-right: 2px;
    color: #e0e0e0;
}

QTabBar::tab:selected {
    background-color: #3c3c3c;
    border-bottom-color: #3c3c3c;
}

QTabBar::tab:hover {
    background-color: #5a5a5a;
}

QMenuBar {
    background-color: #3c3c3c;
    border-bottom: 1px solid #555555;
    color: #e0e0e0;
}

QMenuBar::item {
    padding: 5px 10px;
}

QMenuBar::item:selected {
    background-color: #5a5a5a;
}

QMenu {
    background-color: #3c3c3c;
    border: 1px solid #555555;
    color: #e0e0e0;
}

QMenu::item {
    padding: 5px 20px 5px 10px;
}

QMenu::item:selected {
    background-color: #2a5caa;
}

QMenu::separator {
    height: 1px;
    background-color: #555555;
    margin: 5px 0;
}

QLabel {
    color: #e0e0e0;
}
"""
        
        # 保存深色主题样式表
        self.save_style_sheet("dark", dark_style)
        
        logger.info("默认资源创建完成")

    # ==================== 单例模式 ====================

    _instance = None
    
    @classmethod
    def get_instance(cls, resources_dir: Optional[str] = None) -> 'Resources':
        """获取资源管理器实例（单例模式）"""
        if cls._instance is None:
            cls._instance = cls(resources_dir)
        return cls._instance


if __name__ == "__main__":
    # 测试代码
    import sys
    from PyQt5.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget, QPushButton
    
    logging.basicConfig(level=logging.INFO)
    
    app = QApplication(sys.argv)
    
    # 获取资源管理器实例
    resources = Resources.get_instance()
    
    # 创建默认资源
    resources.create_default_resources()
    
    # 测试窗口
    window = QWidget()
    window.setWindowTitle("资源管理器测试")
    window.resize(400, 300)
    
    layout = QVBoxLayout(window)
    
    # 测试图标
    icon_label = QLabel("图标测试:")
    layout.addWidget(icon_label)
    
    # 测试样式表
    style_sheet = resources.get_style_sheet("default")
    if style_sheet:
        window.setStyleSheet(style_sheet)
        print("默认样式表加载成功")
    else:
        print("默认样式表未找到")
    
    # 测试按钮
    test_button = QPushButton("测试按钮")
    layout.addWidget(test_button)
    
    window.show()
    
    sys.exit(app.exec_())
