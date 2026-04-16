"""
网络工具模块
提供网络相关功能
"""

import logging
import socket
import urllib.parse
from typing import Optional, Tuple, Dict, Any
import requests
from requests.exceptions import RequestException, Timeout, ConnectionError

logger = logging.getLogger(__name__)


class NetworkUtils:
    """网络工具类"""
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """
        检查URL是否有效
        
        Args:
            url: URL字符串
            
        Returns:
            bool: URL是否有效
        """
        try:
            result = urllib.parse.urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    @staticmethod
    def extract_filename_from_url(url: str) -> Optional[str]:
        """
        从URL提取文件名
        
        Args:
            url: URL字符串
            
        Returns:
            Optional[str]: 文件名，失败时返回None
        """
        try:
            parsed = urllib.parse.urlparse(url)
            path = parsed.path
            
            if not path:
                return None
            
            # 获取路径的最后一部分
            filename = path.split('/')[-1]
            
            # 解码URL编码
            filename = urllib.parse.unquote(filename)
            
            # 如果文件名为空或太短，返回None
            if not filename or len(filename) < 3:
                return None
            
            return filename
            
        except Exception as e:
            logger.error(f"从URL提取文件名失败 {url}: {e}")
            return None

    @staticmethod
    def get_url_info(url: str, timeout: int = 10) -> Optional[Dict[str, Any]]:
        """
        获取URL信息（文件大小、类型等）
        
        Args:
            url: URL字符串
            timeout: 超时时间（秒）
            
        Returns:
            Optional[Dict[str, Any]]: URL信息字典，失败时返回None
        """
        try:
            # 发送HEAD请求获取信息
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.head(url, headers=headers, timeout=timeout, allow_redirects=True)
            response.raise_for_status()
            
            info = {
                'url': url,
                'status_code': response.status_code,
                'headers': dict(response.headers),
                'content_length': None,
                'content_type': None,
                'filename': None,
            }
            
            # 获取文件大小
            content_length = response.headers.get('Content-Length')
            if content_length and content_length.isdigit():
                info['content_length'] = int(content_length)
            
            # 获取内容类型
            content_type = response.headers.get('Content-Type')
            if content_type:
                info['content_type'] = content_type.split(';')[0].strip()
            
            # 获取文件名
            content_disposition = response.headers.get('Content-Disposition')
            if content_disposition:
                # 尝试从Content-Disposition提取文件名
                import re
                filename_match = re.search(r'filename="?([^"]+)"?', content_disposition)
                if filename_match:
                    info['filename'] = urllib.parse.unquote(filename_match.group(1))
            
            # 如果没有从header获取到文件名，从URL提取
            if not info['filename']:
                info['filename'] = NetworkUtils.extract_filename_from_url(url)
            
            logger.debug(f"URL信息获取成功: {url}")
            return info
            
        except Timeout:
            logger.error(f"获取URL信息超时: {url}")
            return None
        except ConnectionError:
            logger.error(f"连接失败: {url}")
            return None
        except RequestException as e:
            logger.error(f"获取URL信息失败 {url}: {e}")
            return None
        except Exception as e:
            logger.error(f"未知错误 {url}: {e}")
            return None

    @staticmethod
    def check_internet_connection(timeout: int = 5) -> bool:
        """
        检查互联网连接
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            bool: 是否连接到互联网
        """
        test_urls = [
            'https://www.google.com',
            'https://www.baidu.com',
            'https://www.cloudflare.com',
        ]
        
        for url in test_urls:
            try:
                response = requests.head(url, timeout=timeout)
                if response.status_code < 400:
                    logger.debug(f"互联网连接检查通过: {url}")
                    return True
            except Exception:
                continue
        
        logger.warning("互联网连接检查失败")
        return False

    @staticmethod
    def get_local_ip() -> Optional[str]:
        """
        获取本地IP地址
        
        Returns:
            Optional[str]: 本地IP地址，失败时返回None
        """
        try:
            # 创建一个UDP套接字连接到公共DNS服务器
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect(('8.8.8.8', 80))  # Google DNS
            local_ip = sock.getsockname()[0]
            sock.close()
            return local_ip
        except Exception as e:
            logger.error(f"获取本地IP失败: {e}")
            return None

    @staticmethod
    def get_public_ip(timeout: int = 10) -> Optional[str]:
        """
        获取公网IP地址
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            Optional[str]: 公网IP地址，失败时返回None
        """
        ip_services = [
            'https://api.ipify.org',
            'https://icanhazip.com',
            'https://ident.me',
        ]
        
        for service in ip_services:
            try:
                response = requests.get(service, timeout=timeout)
                if response.status_code == 200:
                    ip = response.text.strip()
                    logger.debug(f"公网IP获取成功: {ip}")
                    return ip
            except Exception as e:
                logger.debug(f"IP服务 {service} 失败: {e}")
                continue
        
        logger.warning("获取公网IP失败")
        return None

    @staticmethod
    def download_file(url: str, save_path: str, timeout: int = 30, chunk_size: int = 8192) -> bool:
        """
        下载文件（简单实现，用于小文件）
        
        Args:
            url: 下载URL
            save_path: 保存路径
            timeout: 超时时间（秒）
            chunk_size: 分块大小
            
        Returns:
            bool: 下载是否成功
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=timeout, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            with open(save_path, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # 可以在这里添加进度回调
                        # if total_size > 0:
                        #     progress = downloaded / total_size * 100
                        #     print(f"下载进度: {progress:.1f}%")
            
            logger.info(f"文件下载成功: {url} -> {save_path}")
            return True
            
        except Timeout:
            logger.error(f"下载文件超时: {url}")
            return False
        except ConnectionError:
            logger.error(f"连接失败: {url}")
            return False
        except RequestException as e:
            logger.error(f"下载文件失败 {url}: {e}")
            return False
        except Exception as e:
            logger.error(f"未知错误 {url}: {e}")
            return False

    @staticmethod
    def test_download_speed(url: str, timeout: int = 10) -> Optional[float]:
        """
        测试下载速度
        
        Args:
            url: 测试URL（应该是一个小文件）
            timeout: 超时时间（秒）
            
        Returns:
            Optional[float]: 下载速度（字节/秒），失败时返回None
        """
        try:
            import time
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            start_time = time.time()
            response = requests.get(url, headers=headers, timeout=timeout, stream=True)
            response.raise_for_status()
            
            # 读取一小部分数据
            chunk_size = 1024 * 100  # 100KB
            total_read = 0
            max_read = 1024 * 1024  # 最多读取1MB
            
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    total_read += len(chunk)
                    if total_read >= max_read:
                        break
            
            end_time = time.time()
            elapsed = end_time - start_time
            
            if elapsed > 0:
                speed = total_read / elapsed  # 字节/秒
                logger.debug(f"下载速度测试: {speed:.2f} B/s")
                return speed
            
            return None
            
        except Exception as e:
            logger.error(f"下载速度测试失败: {e}")
            return None

    @staticmethod
    def format_speed(speed_bytes: float) -> str:
        """
        格式化速度
        
        Args:
            speed_bytes: 速度（字节/秒）
            
        Returns:
            str: 格式化后的速度字符串
        """
        if speed_bytes >= 1024 * 1024:  # MB/s
            return f"{speed_bytes / (1024 * 1024):.2f} MB/s"
        elif speed_bytes >= 1024:  # KB/s
            return f"{speed_bytes / 1024:.2f} KB/s"
        else:  # B/s
            return f"{speed_bytes:.0f} B/s"

    @staticmethod
    def check_port_open(host: str, port: int, timeout: int = 2) -> bool:
        """
        检查端口是否开放
        
        Args:
            host: 主机地址
            port: 端口号
            timeout: 超时时间（秒）
            
        Returns:
            bool: 端口是否开放
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            
            is_open = result == 0
            logger.debug(f"端口检查 {host}:{port} -> {'开放' if is_open else '关闭'}")
            return is_open
            
        except Exception as e:
            logger.error(f"端口检查失败 {host}:{port}: {e}")
            return False

    @staticmethod
    def resolve_hostname(hostname: str) -> Optional[str]:
        """
        解析主机名到IP地址
        
        Args:
            hostname: 主机名
            
        Returns:
            Optional[str]: IP地址，失败时返回None
        """
        try:
            ip = socket.gethostbyname(hostname)
            logger.debug(f"主机名解析 {hostname} -> {ip}")
            return ip
        except socket.gaierror as e:
            logger.error(f"主机名解析失败 {hostname}: {e}")
            return None

    @staticmethod
    def validate_proxy(proxy_url: str, test_url: str = "https://www.google.com", timeout: int = 10) -> bool:
        """
        验证代理是否可用
        
        Args:
            proxy_url: 代理URL（如：http://127.0.0.1:8080）
            test_url: 测试URL
            timeout: 超时时间（秒）
            
        Returns:
            bool: 代理是否可用
        """
        try:
            proxies = {
                'http': proxy_url,
                'https': proxy_url,
            }
            
            response = requests.get(test_url, proxies=proxies, timeout=timeout)
            is_valid = response.status_code < 400
            
            logger.debug(f"代理验证 {proxy_url} -> {'可用' if is_valid else '不可用'}")
            return is_valid
            
        except Exception as e:
            logger.error(f"代理验证失败 {proxy_url}: {e}")
            return False


if __name__ == "__main__":
    # 测试代码
    import tempfile
    
    logging.basicConfig(level=logging.INFO)
    
    print("网络工具测试")
    print("=" * 50)
    
    # 测试URL验证
    test_urls = [
        "https://www.example.com/file.zip",
        "invalid-url",
        "ftp://example.com/file.txt",
    ]
    
    for url in test_urls:
        is_valid = NetworkUtils.is_valid_url(url)
        print(f"URL验证: {url} -> {'有效' if is_valid else '无效'}")
    
    print()
    
    # 测试文件名提取
    test_url = "https://www.example.com/path/to/file.zip?param=value"
    filename = NetworkUtils.extract_filename_from_url(test_url)
    print(f"文件名提取: {test_url} -> {filename}")
    
    print()
    
    # 测试本地IP
    local_ip = NetworkUtils.get_local_ip()
    print(f"本地IP: {local_ip}")
    
    # 测试公网IP（可能会失败）
    # public_ip = NetworkUtils.get_public_ip()
    # print(f"公网IP: {public_ip}")
    
    print()
    
    # 测试互联网连接
    has_internet = NetworkUtils.check_internet_connection()
    print(f"互联网连接: {'有' if has_internet else '无'}")
    
    print()
    
    # 测试端口检查
    ports_to_check = [("localhost", 80), ("localhost", 8080)]
    for host, port in ports_to_check:
        is_open = NetworkUtils.check_port_open(host, port)
        print(f"端口检查 {host}:{port} -> {'开放' if is_open else '关闭'}")
    
    print()
    
    # 测试主机名解析
    hostnames = ["www.google.com", "www.baidu.com"]
    for hostname in hostnames:
        ip = NetworkUtils.resolve_hostname(hostname)
        print(f"主机名解析 {hostname} -> {ip}")
    
    print()
    
    # 测试速度格式化
    speeds = [100, 1024, 1024*1024, 1024*1024*10]
    for speed in speeds:
        formatted = NetworkUtils.format_speed(speed)
        print(f"速度格式化 {speed} B/s -> {formatted}")
    
    print("\n测试完成")