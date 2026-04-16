"""
日志模块
提供统一的日志配置和管理
"""

import logging
import logging.handlers
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any


def setup_logger(
    name: str = "aria2_downloader",
    level: str = "INFO",
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    console: bool = True,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
        log_file: 日志文件路径，None表示不记录到文件
        max_bytes: 日志文件最大大小（字节）
        backup_count: 备份文件数量
        console: 是否输出到控制台
        format_string: 日志格式字符串
        
    Returns:
        logging.Logger: 配置好的日志记录器
    """
    # 获取日志级别
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # 创建或获取日志记录器
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 默认日志格式
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    formatter = logging.Formatter(format_string)
    
    # 控制台处理器
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        try:
            # 确保日志目录存在
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 使用RotatingFileHandler实现日志轮转
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(log_level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            
        except Exception as e:
            print(f"无法创建日志文件处理器: {e}", file=sys.stderr)
    
    return logger


def get_logger(name: str = "aria2_downloader") -> logging.Logger:
    """
    获取日志记录器（如果未配置，使用默认配置）
    
    Args:
        name: 日志记录器名称
        
    Returns:
        logging.Logger: 日志记录器
    """
    logger = logging.getLogger(name)
    
    # 如果记录器没有处理器，使用默认配置
    if not logger.handlers:
        # 尝试从环境变量获取配置
        log_level = os.getenv("LOG_LEVEL", "INFO")
        log_file = os.getenv("LOG_FILE")
        
        logger = setup_logger(
            name=name,
            level=log_level,
            log_file=log_file,
            console=True
        )
    
    return logger


class LogManager:
    """日志管理器"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化日志管理器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.loggers: Dict[str, logging.Logger] = {}
        
        # 默认配置
        self.default_config = {
            "level": "INFO",
            "log_file": None,
            "max_bytes": 10 * 1024 * 1024,  # 10MB
            "backup_count": 5,
            "console": True,
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        }
        
        # 合并配置
        self.config = {**self.default_config, **self.config}
    
    def get_logger(self, name: str) -> logging.Logger:
        """
        获取日志记录器
        
        Args:
            name: 日志记录器名称
            
        Returns:
            logging.Logger: 日志记录器
        """
        if name in self.loggers:
            return self.loggers[name]
        
        # 创建新的日志记录器
        logger = setup_logger(
            name=name,
            level=self.config.get("level", "INFO"),
            log_file=self.config.get("log_file"),
            max_bytes=self.config.get("max_bytes", 10 * 1024 * 1024),
            backup_count=self.config.get("backup_count", 5),
            console=self.config.get("console", True),
            format_string=self.config.get("format"),
        )
        
        self.loggers[name] = logger
        return logger
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新配置字典
        """
        self.config.update(new_config)
        
        # 更新所有已创建的日志记录器
        for name, logger in self.loggers.items():
            # 移除所有处理器
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)
                handler.close()
            
            # 重新配置
            new_logger = setup_logger(
                name=name,
                level=self.config.get("level", "INFO"),
                log_file=self.config.get("log_file"),
                max_bytes=self.config.get("max_bytes", 10 * 1024 * 1024),
                backup_count=self.config.get("backup_count", 5),
                console=self.config.get("console", True),
                format_string=self.config.get("format"),
            )
            
            self.loggers[name] = new_logger
    
    def set_level(self, level: str):
        """
        设置所有日志记录器的级别
        
        Args:
            level: 日志级别
        """
        self.config["level"] = level
        
        for logger in self.loggers.values():
            log_level = getattr(logging, level.upper(), logging.INFO)
            logger.setLevel(log_level)
            
            for handler in logger.handlers:
                handler.setLevel(log_level)
    
    def enable_file_logging(self, log_file: str):
        """
        启用文件日志记录
        
        Args:
            log_file: 日志文件路径
        """
        self.config["log_file"] = log_file
        self.update_config({})


# 全局日志管理器实例
_log_manager: Optional[LogManager] = None


def get_log_manager(config: Optional[Dict[str, Any]] = None) -> LogManager:
    """
    获取全局日志管理器实例
    
    Args:
        config: 配置字典
        
    Returns:
        LogManager: 日志管理器实例
    """
    global _log_manager
    
    if _log_manager is None:
        _log_manager = LogManager(config)
    
    return _log_manager


# 常用日志函数
def debug(msg: str, *args, **kwargs):
    """调试日志"""
    logger = get_logger()
    logger.debug(msg, *args, **kwargs)


def info(msg: str, *args, **kwargs):
    """信息日志"""
    logger = get_logger()
    logger.info(msg, *args, **kwargs)


def warning(msg: str, *args, **kwargs):
    """警告日志"""
    logger = get_logger()
    logger.warning(msg, *args, **kwargs)


def error(msg: str, *args, **kwargs):
    """错误日志"""
    logger = get_logger()
    logger.error(msg, *args, **kwargs)


def critical(msg: str, *args, **kwargs):
    """严重错误日志"""
    logger = get_logger()
    logger.critical(msg, *args, **kwargs)


def exception(msg: str, *args, **kwargs):
    """异常日志（自动包含异常信息）"""
    logger = get_logger()
    logger.exception(msg, *args, **kwargs)


# 上下文管理器，用于临时修改日志级别
class TemporaryLogLevel:
    """临时修改日志级别的上下文管理器"""
    
    def __init__(self, level: str, logger_name: str = "aria2_downloader"):
        """
        初始化
        
        Args:
            level: 临时日志级别
            logger_name: 日志记录器名称
        """
        self.level = level
        self.logger_name = logger_name
        self.original_levels: Dict[str, int] = {}
    
    def __enter__(self):
        """进入上下文"""
        logger = logging.getLogger(self.logger_name)
        
        # 保存原始级别
        self.original_levels[self.logger_name] = logger.level
        
        # 设置新级别
        log_level = getattr(logging, self.level.upper(), logging.INFO)
        logger.setLevel(log_level)
        
        # 同时设置所有处理器的级别
        for handler in logger.handlers:
            handler.setLevel(log_level)
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文"""
        logger = logging.getLogger(self.logger_name)
        
        # 恢复原始级别
        if self.logger_name in self.original_levels:
            original_level = self.original_levels[self.logger_name]
            logger.setLevel(original_level)
            
            # 恢复所有处理器的级别
            for handler in logger.handlers:
                handler.setLevel(original_level)


if __name__ == "__main__":
    # 测试代码
    import tempfile
    
    print("日志模块测试")
    print("=" * 50)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # 测试文件日志
        log_file = Path(tmpdir) / "test.log"
        
        # 配置日志
        logger = setup_logger(
            name="test_logger",
            level="DEBUG",
            log_file=str(log_file),
            console=True,
        )
        
        # 测试不同级别的日志
        logger.debug("这是一条调试消息")
        logger.info("这是一条信息消息")
        logger.warning("这是一条警告消息")
        logger.error("这是一条错误消息")
        
        # 测试异常日志
        try:
            raise ValueError("测试异常")
        except ValueError:
            logger.exception("捕获到异常")
        
        # 检查日志文件
        if log_file.exists():
            print(f"\n日志文件内容 ({log_file}):")
            print("-" * 50)
            with open(log_file, 'r', encoding='utf-8') as f:
                print(f.read())
        
        print("\n" + "=" * 50)
        
        # 测试日志管理器
        print("\n测试日志管理器")
        
        config = {
            "level": "DEBUG",
            "log_file": str(Path(tmpdir) / "manager.log"),
        }
        
        manager = LogManager(config)
        test_logger = manager.get_logger("manager_test")
        
        test_logger.debug("管理器调试消息")
        test_logger.info("管理器信息消息")
        
        # 测试临时修改日志级别
        print("\n测试临时修改日志级别")
        
        with TemporaryLogLevel("ERROR", "test_logger"):
            logger.debug("这条消息不应该出现（级别为ERROR）")
            logger.error("这条错误消息应该出现")
        
        logger.debug("级别恢复后，这条调试消息应该出现")
        
        print("\n测试完成")