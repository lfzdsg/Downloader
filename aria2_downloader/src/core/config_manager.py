"""
配置管理器模块
管理应用程序配置的加载、保存和访问
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
import yaml

logger = logging.getLogger(__name__)


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_dir: Optional[str] = None, config_file: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_dir: 配置目录路径（默认：~/.config/aria2_downloader）
            config_file: 配置文件路径（默认：config_dir/config.yaml）
        """
        # 确定配置目录
        if config_dir:
            self.config_dir = Path(config_dir)
        else:
            project_root = Path(__file__).resolve().parents[2]
            self.config_dir = project_root / "config"
        
        # 确定配置文件
        if config_file:
            self.config_file = Path(config_file)
        else:
            self.config_file = self.config_dir / "config.yaml"
        
        # 确保配置目录存在
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # 配置数据
        self._config: Dict[str, Any] = {}
        self._default_config: Dict[str, Any] = {}
        
        # 加载默认配置
        self._load_default_config()
        
        # 加载用户配置
        self.load()
        
        logger.info(f"配置管理器初始化完成，配置文件: {self.config_file}")

    def _load_default_config(self):
        """加载默认配置"""
        # 这里可以硬编码默认配置，或者从资源文件加载
        self._default_config = {
            "download": {
                "directory": str(Path.home() / "Downloads"),
                "max_concurrent_downloads": 5,
                "max_connection_per_server": 16,
                "min_split_size": 20,
                "split": 5,
                "continue": True,
                "always_resume": True,
            },
            "network": {
                "max_download_limit": 0,
                "max_upload_limit": 0,
                "timeout": 60,
                "retry_count": 5,
                "proxy": {
                    "enabled": False,
                    "type": "http",
                    "host": "127.0.0.1",
                    "port": 8080,
                    "username": "",
                    "password": "",
                },
            },
            "ui": {
                "theme": "system",
                "language": "zh_CN",
                "font_size": 12,
                "speed_unit": "auto",
                "auto_hide_completed": 0,
                "start_minimized": False,
                "close_to_tray": False,
            },
            "notifications": {
                "download_complete": True,
                "download_failed": True,
                "all_tasks_complete": True,
                "play_sound": False,
                "sound_file": "",
            },
            "advanced": {
                "log_level": "INFO",
                "log_file": str(self.config_dir / "aria2_downloader.log"),
                "auto_save_interval": 30,
                "auto_check_update": True,
                "enable_rpc_server": True,
                "rpc_port": 6800,
                "rpc_secret": "",
                "enable_websocket": True,
            },
            "history": {
                "save_history": True,
                "max_history_items": 1000,
                "auto_cleanup_days": 30,
            },
        }

    def load(self) -> bool:
        """
        加载配置文件

        Returns:
            bool: 加载是否成功
        """
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = yaml.safe_load(f) or {}
                
                # 合并配置（用户配置覆盖默认配置）
                self._config = self._deep_merge(self._default_config, user_config)
                logger.info(f"配置文件加载成功: {self.config_file}")
                return True
            else:
                # 使用默认配置
                self._config = self._default_config.copy()
                logger.info("配置文件不存在，使用默认配置")
                # 保存默认配置
                self.save()
                return True
                
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            # 使用默认配置
            self._config = self._default_config.copy()
            return False

    def save(self) -> bool:
        """
        保存配置文件

        Returns:
            bool: 保存是否成功
        """
        try:
            # 确保配置目录存在
            self.config_dir.mkdir(parents=True, exist_ok=True)
            
            # 保存配置
            with open(self.config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True, indent=2)
            
            logger.debug(f"配置文件保存成功: {self.config_file}")
            return True
            
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键（支持点号分隔，如 "download.directory"）
            default: 默认值（如果键不存在）

        Returns:
            Any: 配置值
        """
        try:
            # 分割键路径
            keys = key.split('.')
            value = self._config
            
            # 遍历嵌套字典
            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
            
        except Exception as e:
            logger.debug(f"获取配置失败 {key}: {e}")
            return default

    def set(self, key: str, value: Any, auto_save: bool = False) -> bool:
        """
        设置配置值

        Args:
            key: 配置键（支持点号分隔）
            value: 配置值
            auto_save: 是否自动保存

        Returns:
            bool: 设置是否成功
        """
        try:
            # 分割键路径
            keys = key.split('.')
            config = self._config
            
            # 创建或遍历嵌套字典
            for i, k in enumerate(keys[:-1]):
                if k not in config or not isinstance(config[k], dict):
                    config[k] = {}
                config = config[k]
            
            # 设置值
            config[keys[-1]] = value
            
            # 自动保存
            if auto_save:
                self.save()
            
            logger.debug(f"设置配置: {key} = {value}")
            return True
            
        except Exception as e:
            logger.error(f"设置配置失败 {key}: {e}")
            return False

    def delete(self, key: str, auto_save: bool = False) -> bool:
        """
        删除配置键

        Args:
            key: 配置键
            auto_save: 是否自动保存

        Returns:
            bool: 删除是否成功
        """
        try:
            # 分割键路径
            keys = key.split('.')
            config = self._config
            
            # 遍历到父级
            for k in keys[:-1]:
                if k not in config or not isinstance(config[k], dict):
                    return False
                config = config[k]
            
            # 删除键
            if keys[-1] in config:
                del config[keys[-1]]
                
                # 自动保存
                if auto_save:
                    self.save()
                
                logger.debug(f"删除配置: {key}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"删除配置失败 {key}: {e}")
            return False

    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return self._config.copy()

    def reset_to_defaults(self, save: bool = True) -> bool:
        """
        重置为默认配置

        Args:
            save: 是否保存到文件

        Returns:
            bool: 重置是否成功
        """
        self._config = self._default_config.copy()
        
        if save:
            return self.save()
        
        return True

    def get_aria2_config(self) -> Dict[str, Any]:
        """
        获取 aria2c 配置

        Returns:
            Dict[str, Any]: aria2c 配置字典
        """
        download_config = self.get("download", {})
        network_config = self.get("network", {})
        advanced_config = self.get("advanced", {})
        
        aria2_config = {
            # 下载设置
            "dir": download_config.get("directory", str(Path.home() / "Downloads")),
            "continue": download_config.get("continue", True),
            "max-concurrent-downloads": download_config.get("max_concurrent_downloads", 5),
            "max-connection-per-server": download_config.get("max_connection_per_server", 16),
            "split": download_config.get("split", 5),
            "min-split-size": f"{download_config.get('min_split_size', 20)}M",
            
            # 网络设置
            "max-overall-download-limit": str(network_config.get("max_download_limit", 0) * 1024),
            "max-overall-upload-limit": str(network_config.get("max_upload_limit", 0) * 1024),
            "timeout": network_config.get("timeout", 60),
            "retry-wait": 10,
            "max-tries": network_config.get("retry_count", 5),
            
            # RPC 设置
            "enable-rpc": advanced_config.get("enable_rpc_server", True),
            "rpc-listen-port": advanced_config.get("rpc_port", 6800),
            "rpc-secret": advanced_config.get("rpc_secret", ""),
            "rpc-listen-all": True,
            "rpc-allow-origin-all": True,
        }
        
        # 代理设置
        proxy_config = network_config.get("proxy", {})
        if proxy_config.get("enabled", False):
            proxy_type = proxy_config.get("type", "http")
            proxy_host = proxy_config.get("host", "127.0.0.1")
            proxy_port = proxy_config.get("port", 8080)
            proxy_user = proxy_config.get("username", "")
            proxy_pass = proxy_config.get("password", "")
            
            if proxy_user and proxy_pass:
                aria2_config["all-proxy"] = f"{proxy_type}://{proxy_user}:{proxy_pass}@{proxy_host}:{proxy_port}"
            else:
                aria2_config["all-proxy"] = f"{proxy_type}://{proxy_host}:{proxy_port}"
        
        return aria2_config

    def save_aria2_config(self, config_file: Optional[str] = None) -> bool:
        """
        保存 aria2c 配置文件

        Args:
            config_file: 配置文件路径（默认：config_dir/aria2.conf）

        Returns:
            bool: 保存是否成功
        """
        try:
            if config_file is None:
                config_file = self.config_dir / "aria2.conf"
            
            config_file = Path(config_file)
            config_file.parent.mkdir(parents=True, exist_ok=True)
            
            aria2_config = self.get_aria2_config()
            
            with open(config_file, 'w', encoding='utf-8') as f:
                for key, value in aria2_config.items():
                    if key == "rpc-secret" and not value:
                        continue
                    if value is not None:
                        f.write(f"{key}={self._format_aria2_value(value)}\n")
            
            logger.info(f"aria2c 配置文件保存成功: {config_file}")
            return True
            
        except Exception as e:
            logger.error(f"保存 aria2c 配置文件失败: {e}")
            return False

    # ==================== 工具方法 ====================

    @staticmethod
    def _format_aria2_value(value: Any) -> str:
        """Format Python values for aria2.conf."""
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    @staticmethod
    def _deep_merge(base: Dict, update: Dict) -> Dict:
        """
        深度合并两个字典

        Args:
            base: 基础字典
            update: 更新字典

        Returns:
            Dict: 合并后的字典
        """
        result = base.copy()
        
        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ConfigManager._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result

    def get_config_file_path(self) -> Path:
        """获取配置文件路径"""
        return self.config_file

    def get_config_dir_path(self) -> Path:
        """获取配置目录路径"""
        return self.config_dir

    def __str__(self) -> str:
        """字符串表示"""
        return f"ConfigManager(config_file={self.config_file})"


# 工具函数
def get_config_manager() -> ConfigManager:
    """获取配置管理器实例（单例模式）"""
    if not hasattr(get_config_manager, "_instance"):
        get_config_manager._instance = ConfigManager()
    return get_config_manager._instance


if __name__ == "__main__":
    # 测试代码
    import tempfile
    
    logging.basicConfig(level=logging.INFO)
    
    # 创建临时配置目录
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"测试配置目录: {tmpdir}")
        
        # 创建配置管理器
        config = ConfigManager(config_dir=tmpdir)
        
        # 测试获取配置
        print("\n测试获取配置:")
        download_dir = config.get("download.directory")
        print(f"下载目录: {download_dir}")
        
        max_concurrent = config.get("download.max_concurrent_downloads")
        print(f"最大并发数: {max_concurrent}")
        
        # 测试设置配置
        print("\n测试设置配置:")
        config.set("download.directory", "/tmp/test_downloads", auto_save=True)
        new_dir = config.get("download.directory")
        print(f"新下载目录: {new_dir}")
        
        # 测试获取所有配置
        print("\n测试获取所有配置:")
        all_config = config.get_all()
        print(f"配置项数量: {len(str(all_config))} 字符")
        
        # 测试 aria2 配置
        print("\n测试 aria2 配置:")
        aria2_config = config.get_aria2_config()
        print(f"aria2 配置项: {len(aria2_config)} 个")
        for key, value in list(aria2_config.items())[:5]:
            print(f"  {key}: {value}")
        
        # 测试保存 aria2 配置
        aria2_config_file = Path(tmpdir) / "aria2_test.conf"
        config.save_aria2_config(str(aria2_config_file))
        print(f"\naria2 配置文件已保存: {aria2_config_file}")
        
        # 测试重置配置
        print("\n测试重置配置:")
        config.reset_to_defaults(save=False)
        reset_dir = config.get("download.directory")
        print(f"重置后下载目录: {reset_dir}")
        
        print("\n测试完成")
