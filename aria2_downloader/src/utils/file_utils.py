"""
文件工具模块
提供文件操作相关功能
"""

import logging
import os
import shutil
import hashlib
from pathlib import Path
from typing import Optional, Tuple, List, Union
import mimetypes

logger = logging.getLogger(__name__)


def format_size(size_bytes: int) -> str:
    """
    格式化文件大小为人类可读的格式
    
    Args:
        size_bytes: 文件大小（字节）
        
    Returns:
        str: 格式化后的文件大小
    """
    if size_bytes == 0:
        return "0 B"
    
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    unit_index = 0
    
    while size_bytes >= 1024 and unit_index < len(units) - 1:
        size_bytes /= 1024.0
        unit_index += 1
    
    if unit_index == 0:
        return f"{size_bytes} {units[unit_index]}"
    else:
        return f"{size_bytes:.2f} {units[unit_index]}"


def sanitize_filename(filename: str) -> str:
    """
    清理文件名，移除危险字符
    
    Args:
        filename: 原始文件名
        
    Returns:
        str: 清理后的文件名
    """
    return FileUtils.sanitize_filename(filename)


class FileUtils:
    """文件工具类"""
    
    @staticmethod
    def ensure_directory(directory: Union[str, Path]) -> bool:
        """
        确保目录存在，如果不存在则创建
        
        Args:
            directory: 目录路径
            
        Returns:
            bool: 目录是否存在或创建成功
        """
        try:
            path = Path(directory)
            path.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"创建目录失败 {directory}: {e}")
            return False

    @staticmethod
    def get_file_size(file_path: Union[str, Path]) -> int:
        """
        获取文件大小（字节）
        
        Args:
            file_path: 文件路径
            
        Returns:
            int: 文件大小，文件不存在时返回-1
        """
        try:
            path = Path(file_path)
            if path.exists() and path.is_file():
                return path.stat().st_size
            return -1
        except Exception as e:
            logger.error(f"获取文件大小失败 {file_path}: {e}")
            return -1

    @staticmethod
    def get_directory_size(directory: Union[str, Path]) -> int:
        """
        获取目录大小（字节）
        
        Args:
            directory: 目录路径
            
        Returns:
            int: 目录大小，目录不存在时返回-1
        """
        try:
            path = Path(directory)
            if not path.exists() or not path.is_dir():
                return -1
            
            total_size = 0
            for file_path in path.rglob('*'):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            
            return total_size
        except Exception as e:
            logger.error(f"获取目录大小失败 {directory}: {e}")
            return -1

    @staticmethod
    def format_size(size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 文件大小（字节）
            
        Returns:
            str: 格式化后的大小字符串
        """
        if size_bytes < 0:
            return "未知"
        
        if size_bytes >= 1024 * 1024 * 1024:  # GB
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
        elif size_bytes >= 1024 * 1024:  # MB
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        elif size_bytes >= 1024:  # KB
            return f"{size_bytes / 1024:.2f} KB"
        else:  # B
            return f"{size_bytes} B"

    @staticmethod
    def get_file_hash(file_path: Union[str, Path], algorithm: str = "md5") -> Optional[str]:
        """
        计算文件哈希值
        
        Args:
            file_path: 文件路径
            algorithm: 哈希算法（md5, sha1, sha256）
            
        Returns:
            Optional[str]: 哈希值，失败时返回None
        """
        try:
            path = Path(file_path)
            if not path.exists() or not path.is_file():
                return None
            
            # 选择哈希算法
            if algorithm == "md5":
                hash_obj = hashlib.md5()
            elif algorithm == "sha1":
                hash_obj = hashlib.sha1()
            elif algorithm == "sha256":
                hash_obj = hashlib.sha256()
            else:
                logger.error(f"不支持的哈希算法: {algorithm}")
                return None
            
            # 计算哈希
            with open(path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_obj.update(chunk)
            
            return hash_obj.hexdigest()
            
        except Exception as e:
            logger.error(f"计算文件哈希失败 {file_path}: {e}")
            return None

    @staticmethod
    def get_file_extension(file_path: Union[str, Path]) -> str:
        """
        获取文件扩展名
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 文件扩展名（小写，包含点）
        """
        path = Path(file_path)
        suffix = path.suffix.lower()
        return suffix if suffix else ""

    @staticmethod
    def get_mime_type(file_path: Union[str, Path]) -> Optional[str]:
        """
        获取文件的MIME类型
        
        Args:
            file_path: 文件路径
            
        Returns:
            Optional[str]: MIME类型，失败时返回None
        """
        try:
            mime_type, _ = mimetypes.guess_type(str(file_path))
            return mime_type
        except Exception as e:
            logger.error(f"获取MIME类型失败 {file_path}: {e}")
            return None

    @staticmethod
    def is_safe_filename(filename: str) -> bool:
        """
        检查文件名是否安全（不包含危险字符）
        
        Args:
            filename: 文件名
            
        Returns:
            bool: 文件名是否安全
        """
        # 危险字符
        dangerous_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        
        for char in dangerous_chars:
            if char in filename:
                return False
        
        # 检查保留文件名（Windows）
        reserved_names = [
            'CON', 'PRN', 'AUX', 'NUL',
            'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
            'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9',
        ]
        
        name_without_ext = Path(filename).stem.upper()
        if name_without_ext in reserved_names:
            return False
        
        return True

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        清理文件名，移除危险字符
        
        Args:
            filename: 原始文件名
            
        Returns:
            str: 清理后的文件名
        """
        # 移除危险字符
        dangerous_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
        safe_name = filename
        
        for char in dangerous_chars:
            safe_name = safe_name.replace(char, '_')
        
        # 移除开头和结尾的空格和点
        safe_name = safe_name.strip('. ')
        
        # 如果文件名为空，使用默认名称
        if not safe_name:
            safe_name = "unnamed_file"
        
        return safe_name

    @staticmethod
    def get_unique_filename(file_path: Union[str, Path]) -> Path:
        """
        获取唯一的文件名（如果文件已存在，添加数字后缀）
        
        Args:
            file_path: 文件路径
            
        Returns:
            Path: 唯一的文件路径
        """
        path = Path(file_path)
        
        if not path.exists():
            return path
        
        # 获取文件名和扩展名
        stem = path.stem
        suffix = path.suffix
        parent = path.parent
        
        # 尝试添加数字后缀
        counter = 1
        while True:
            new_name = f"{stem} ({counter}){suffix}"
            new_path = parent / new_name
            
            if not new_path.exists():
                return new_path
            
            counter += 1

    @staticmethod
    def copy_file(src: Union[str, Path], dst: Union[str, Path], overwrite: bool = False) -> bool:
        """
        复制文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            overwrite: 是否覆盖已存在的文件
            
        Returns:
            bool: 复制是否成功
        """
        try:
            src_path = Path(src)
            dst_path = Path(dst)
            
            if not src_path.exists() or not src_path.is_file():
                logger.error(f"源文件不存在: {src}")
                return False
            
            if dst_path.exists():
                if not overwrite:
                    logger.error(f"目标文件已存在: {dst}")
                    return False
                else:
                    # 备份原文件
                    backup_path = dst_path.with_suffix(dst_path.suffix + '.bak')
                    shutil.copy2(dst_path, backup_path)
            
            # 确保目标目录存在
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 复制文件
            shutil.copy2(src_path, dst_path)
            
            logger.debug(f"文件复制成功: {src} -> {dst}")
            return True
            
        except Exception as e:
            logger.error(f"复制文件失败 {src} -> {dst}: {e}")
            return False

    @staticmethod
    def move_file(src: Union[str, Path], dst: Union[str, Path], overwrite: bool = False) -> bool:
        """
        移动文件
        
        Args:
            src: 源文件路径
            dst: 目标文件路径
            overwrite: 是否覆盖已存在的文件
            
        Returns:
            bool: 移动是否成功
        """
        try:
            src_path = Path(src)
            dst_path = Path(dst)
            
            if not src_path.exists() or not src_path.is_file():
                logger.error(f"源文件不存在: {src}")
                return False
            
            if dst_path.exists():
                if not overwrite:
                    logger.error(f"目标文件已存在: {dst}")
                    return False
                else:
                    # 删除已存在的文件
                    dst_path.unlink()
            
            # 确保目标目录存在
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 移动文件
            shutil.move(src_path, dst_path)
            
            logger.debug(f"文件移动成功: {src} -> {dst}")
            return True
            
        except Exception as e:
            logger.error(f"移动文件失败 {src} -> {dst}: {e}")
            return False

    @staticmethod
    def delete_file(file_path: Union[str, Path]) -> bool:
        """
        删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 删除是否成功
        """
        try:
            path = Path(file_path)
            
            if not path.exists():
                logger.warning(f"文件不存在: {file_path}")
                return True
            
            if not path.is_file():
                logger.error(f"不是文件: {file_path}")
                return False
            
            path.unlink()
            logger.debug(f"文件删除成功: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"删除文件失败 {file_path}: {e}")
            return False

    @staticmethod
    def list_files(directory: Union[str, Path], pattern: str = "*", recursive: bool = False) -> List[Path]:
        """
        列出目录中的文件
        
        Args:
            directory: 目录路径
            pattern: 文件模式（如 "*.txt"）
            recursive: 是否递归查找
            
        Returns:
            List[Path]: 文件路径列表
        """
        try:
            dir_path = Path(directory)
            
            if not dir_path.exists() or not dir_path.is_dir():
                logger.error(f"目录不存在: {directory}")
                return []
            
            if recursive:
                files = list(dir_path.rglob(pattern))
            else:
                files = list(dir_path.glob(pattern))
            
            # 过滤掉目录
            files = [f for f in files if f.is_file()]
            
            return files
            
        except Exception as e:
            logger.error(f"列出文件失败 {directory}: {e}")
            return []

    @staticmethod
    def get_available_space(directory: Union[str, Path]) -> int:
        """
        获取目录所在磁盘的可用空间（字节）
        
        Args:
            directory: 目录路径
            
        Returns:
            int: 可用空间（字节），失败时返回-1
        """
        try:
            import shutil
            total, used, free = shutil.disk_usage(directory)
            return free
        except Exception as e:
            logger.error(f"获取可用空间失败 {directory}: {e}")
            return -1

    @staticmethod
    def has_enough_space(directory: Union[str, Path], required_size: int) -> bool:
        """
        检查是否有足够的磁盘空间
        
        Args:
            directory: 目录路径
            required_size: 需要的空间大小（字节）
            
        Returns:
            bool: 是否有足够空间
        """
        available = FileUtils.get_available_space(directory)
        if available < 0:
            return False
        
        return available >= required_size


if __name__ == "__main__":
    # 测试代码
    import tempfile
    
    logging.basicConfig(level=logging.INFO)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        print(f"测试目录: {tmpdir}")
        
        # 测试确保目录
        test_dir = Path(tmpdir) / "test" / "subdir"
        result = FileUtils.ensure_directory(test_dir)
        print(f"创建目录: {result}")
        
        # 测试文件操作
        test_file = test_dir / "test.txt"
        test_file.write_text("Hello, World!")
        
        # 测试文件大小
        size = FileUtils.get_file_size(test_file)
        print(f"文件大小: {size} bytes")
        print(f"格式化大小: {FileUtils.format_size(size)}")
        
        # 测试文件哈希
        file_hash = FileUtils.get_file_hash(test_file, "md5")
        print(f"文件MD5: {file_hash}")
        
        # 测试文件名清理
        dangerous_name = "test<file>.txt"
        safe_name = FileUtils.sanitize_filename(dangerous_name)
        print(f"文件名清理: {dangerous_name} -> {safe_name}")
        
        # 测试唯一文件名
        unique_path = FileUtils.get_unique_filename(test_file)
        print(f"唯一文件名: {unique_path}")
        
        # 测试复制文件
        copy_path = test_dir / "test_copy.txt"
        result = FileUtils.copy_file(test_file, copy_path)
        print(f"复制文件: {result}")
        
        # 测试移动文件
        move_path = test_dir / "test_moved.txt"
        result = FileUtils.move_file(copy_path, move_path)
        print(f"移动文件: {result}")
        
        # 测试删除文件
        result = FileUtils.delete_file(move_path)
        print(f"删除文件: {result}")
        
        # 测试列出文件
        files = FileUtils.list_files(test_dir, "*.txt")
        print(f"列出文件: {[f.name for f in files]}")
        
        # 测试可用空间
        space = FileUtils.get_available_space(tmpdir)
        print(f"可用空间: {FileUtils.format_size(space)}")
        
        print("\n测试完成")