# aria2_downloader 开发指南

本文档为开发者提供 aria2_downloader 项目的开发环境设置、代码结构、贡献指南和发布流程。

## 目录

1. [开发环境设置](#开发环境设置)
2. [项目结构](#项目结构)
3. [代码架构](#代码架构)
4. [API 文档](#api-文档)
5. [测试指南](#测试指南)
6. [代码风格](#代码风格)
7. [贡献指南](#贡献指南)
8. [发布流程](#发布流程)
9. [故障排除](#故障排除)

## 开发环境设置

### 系统要求
- **Python**: 3.8 或更高版本
- **Git**: 版本控制工具
- **IDE**: VS Code, PyCharm 或其他 Python IDE
- **操作系统**: Windows 10+, macOS 10.15+, Linux

### 步骤 1: 克隆仓库
```bash
git clone https://github.com/yourusername/aria2_downloader.git
cd aria2_downloader
```

### 步骤 2: 创建虚拟环境
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 步骤 3: 安装开发依赖
```bash
# 安装基础依赖
pip install -r requirements.txt

# 安装开发工具
pip install pytest pytest-qt black flake8 mypy pylint
```

### 步骤 4: 安装 aria2c
确保 aria2c 已安装并可在 PATH 中访问：
```bash
# 验证安装
aria2c --version
```

### 步骤 5: 预提交钩子（可选）
```bash
# 安装 pre-commit
pip install pre-commit

# 设置预提交钩子
pre-commit install
```

## 项目结构

```
aria2_downloader/
├── src/                          # 源代码目录
│   ├── __init__.py              # 包初始化文件
│   ├── main.py                  # 主程序入口
│   ├── core/                    # 核心功能模块
│   │   ├── __init__.py
│   │   ├── aria2_client.py      # aria2c RPC 客户端
│   │   ├── download_manager.py  # 下载管理器
│   │   ├── task_queue.py        # 任务队列
│   │   └── config_manager.py    # 配置管理器
│   ├── gui/                     # GUI 界面模块
│   │   ├── __init__.py
│   │   ├── main_window.py       # 主窗口
│   │   ├── task_list.py         # 任务列表组件
│   │   ├── add_task_dialog.py   # 添加任务对话框
│   │   ├── settings_dialog.py   # 设置对话框
│   │   └── resources.py         # 资源管理器
│   └── utils/                   # 工具函数
│       ├── __init__.py
│       ├── file_utils.py        # 文件操作工具
│       ├── network_utils.py     # 网络工具
│       └── logger.py            # 日志模块
├── config/                      # 配置文件
│   ├── aria2.conf              # aria2c 配置文件
│   └── default_config.yaml     # 应用程序默认配置
├── resources/                   # 资源文件
│   ├── icons/                  # 图标文件
│   ├── styles/                 # 样式表
│   └── translations/           # 多语言文件
├── tests/                       # 测试文件
│   ├── __init__.py
│   ├── test_core/              # 核心模块测试
│   ├── test_gui/               # GUI 模块测试
│   └── test_utils/             # 工具模块测试
├── docs/                        # 文档
│   ├── INSTALL.md              # 安装指南
│   ├── USER_GUIDE.md           # 用户指南
│   └── DEVELOPMENT.md          # 开发指南
├── scripts/                     # 脚本文件
│   ├── install_dependencies.bat
│   ├── install_dependencies.sh
│   ├── start_aria2.bat
│   └── start_aria2.sh
├── .gitignore                  # Git 忽略文件
├── requirements.txt            # Python 依赖
├── setup.py                   # 安装脚本
├── README.md                  # 项目说明
├── LICENSE                    # 许可证文件
└── pyproject.toml            # 项目配置（可选）
```

## 代码架构

### 模块职责

#### 1. 核心模块 (core/)
- **aria2_client.py**: 封装 aria2c JSON-RPC API，提供高级接口
- **download_manager.py**: 管理下载任务的生命周期和状态
- **task_queue.py**: 实现任务队列和优先级调度
- **config_manager.py**: 管理应用程序配置和持久化

#### 2. GUI 模块 (gui/)
- **main_window.py**: 应用程序主窗口，协调各组件
- **task_list.py**: 显示和管理下载任务的列表组件
- **add_task_dialog.py**: 添加新下载任务的对话框
- **settings_dialog.py**: 应用程序设置对话框
- **resources.py**: 管理图标、样式表等资源

#### 3. 工具模块 (utils/)
- **file_utils.py**: 文件系统操作工具函数
- **network_utils.py**: 网络相关工具函数
- **logger.py**: 日志记录配置和工具

### 设计模式

#### 1. 观察者模式
用于 GUI 组件和下载状态之间的通信：
```python
# 下载状态变化时通知观察者
class DownloadManager:
    def __init__(self):
        self._observers = []
    
    def add_observer(self, observer):
        self._observers.append(observer)
    
    def notify_observers(self, event):
        for observer in self._observers:
            observer.on_download_event(event)
```

#### 2. 工厂模式
用于创建不同类型的下载任务：
```python
class TaskFactory:
    @staticmethod
    def create_task(task_type, **kwargs):
        if task_type == "http":
            return HTTPDownloadTask(**kwargs)
        elif task_type == "torrent":
            return TorrentDownloadTask(**kwargs)
        # ...
```

#### 3. 策略模式
用于不同的下载策略：
```python
class DownloadStrategy:
    def download(self, url, destination):
        raise NotImplementedError

class SequentialDownloadStrategy(DownloadStrategy):
    def download(self, url, destination):
        # 顺序下载实现
        pass

class ParallelDownloadStrategy(DownloadStrategy):
    def download(self, url, destination):
        # 并行下载实现
        pass
```

### 线程安全
- **主线程**: 负责 GUI 更新和用户交互
- **工作线程**: 负责下载操作和网络通信
- **线程通信**: 使用信号槽机制（PyQt）或队列进行线程间通信

## API 文档

### aria2_client.py

#### `Aria2Client` 类
```python
class Aria2Client:
    """aria2c JSON-RPC 客户端"""
    
    def __init__(self, host="localhost", port=6800, secret=None):
        """
        初始化 aria2c 客户端
        
        Args:
            host: aria2c RPC 服务器主机
            port: aria2c RPC 服务器端口
            secret: RPC 密钥（可选）
        """
    
    def add_uri(self, uris, options=None):
        """
        添加下载任务
        
        Args:
            uris: 下载链接列表
            options: 下载选项字典
        
        Returns:
            任务 GID
        """
    
    def get_status(self, gid):
        """
        获取任务状态
        
        Args:
            gid: 任务 GID
        
        Returns:
            任务状态字典
        """
    
    def pause(self, gid):
        """暂停任务"""
    
    def unpause(self, gid):
        """继续任务"""
    
    def remove(self, gid):
        """删除任务"""
```

### download_manager.py

#### `DownloadManager` 类
```python
class DownloadManager:
    """下载管理器"""
    
    def __init__(self, config=None):
        """
        初始化下载管理器
        
        Args:
            config: 配置字典
        """
    
    def add_task(self, url, destination=None, options=None):
        """
        添加下载任务
        
        Args:
            url: 下载链接
            destination: 保存路径
            options: 下载选项
        
        Returns:
            任务 ID
        """
    
    def get_task(self, task_id):
        """
        获取任务信息
        
        Args:
            task_id: 任务 ID
        
        Returns:
            任务信息字典
        """
    
    def pause_task(self, task_id):
        """暂停任务"""
    
    def resume_task(self, task_id):
        """继续任务"""
    
    def cancel_task(self, task_id):
        """取消任务"""
```

### config_manager.py

#### `ConfigManager` 类
```python
class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_file=None):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
    
    def get(self, key, default=None):
        """
        获取配置值
        
        Args:
            key: 配置键
            default: 默认值
        
        Returns:
            配置值
        """
    
    def set(self, key, value):
        """
        设置配置值
        
        Args:
            key: 配置键
            value: 配置值
        """
    
    def save(self):
        """保存配置到文件"""
    
    def load(self):
        """从文件加载配置"""
```

## 测试指南

### 测试环境设置
```bash
# 安装测试依赖
pip install pytest pytest-qt pytest-cov

# 运行所有测试
pytest tests/ -v

# 运行特定模块测试
pytest tests/test_core/ -v

# 生成测试覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

### 测试类型

#### 1. 单元测试
测试单个函数或类的功能：
```python
# tests/test_core/test_aria2_client.py
def test_add_uri():
    client = Aria2Client()
    # 模拟测试
    result = client.add_uri(["http://example.com/file.zip"])
    assert result is not None
```

#### 2. 集成测试
测试模块间的交互：
```python
# tests/test_integration/test_download_flow.py
def test_download_flow():
    manager = DownloadManager()
    task_id = manager.add_task("http://example.com/file.zip")
    status = manager.get_task(task_id)
    assert status["state"] == "active"
```

#### 3. GUI 测试
使用 pytest-qt 测试 GUI 组件：
```python
# tests/test_gui/test_main_window.py
def test_main_window(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    
    # 测试按钮点击
    qtbot.mouseClick(window.add_task_button, Qt.LeftButton)
    assert window.add_task_dialog.isVisible()
```

#### 4. 性能测试
测试下载性能和大文件处理：
```python
# tests/test_performance/test_large_file.py
def test_large_file_download():
    # 测试大文件下载性能
    pass
```

### 测试数据
测试数据位于 `tests/fixtures/` 目录：
- `sample_urls.txt`: 测试用下载链接
- `test_config.yaml`: 测试配置文件
- `mock_responses/`: 模拟网络响应

### 测试覆盖率目标
- 核心模块: ≥ 90%
- GUI 模块: ≥ 80%
- 工具模块: ≥ 95%
- 总体覆盖率: ≥ 85%

## 代码风格

### Python 代码规范
遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) 规范：

#### 命名约定
- **类名**: 使用 `CamelCase`
- **函数/方法名**: 使用 `snake_case`
- **变量名**: 使用 `snake_case`
- **常量**: 使用 `UPPER_CASE`

#### 代码格式化
使用 Black 进行自动格式化：
```bash
# 格式化所有代码
black src/

# 检查格式
black --check src/
```

#### 代码质量检查
使用 flake8 进行代码质量检查：
```bash
# 运行代码检查
flake8 src/

# 忽略特定规则
flake8 src/ --ignore=E501,W503
```

#### 类型提示
使用类型提示提高代码可读性：
```python
from typing import List, Dict, Optional

def add_task(
    url: str,
    destination: Optional[str] = None,
    options: Optional[Dict[str, any]] = None
) -> str:
    """添加下载任务"""
    pass
```

### 提交信息规范
使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
<类型>[可选的作用域]: <描述>

[可选的正文]

[可选的脚注]
```

类型包括：
- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 代码重构
- `test`: 测试相关
- `chore`: 构建过程或辅助工具变动

示例：
```
feat(download): 添加批量下载功能

- 支持从文本文件导入多个链接
- 添加批量下载进度显示
- 优化批量下载错误处理

Closes #123
```

## 贡献指南

### 贡献流程

#### 1. Fork 仓库
1. 访问项目 GitHub 页面
2. 点击 "Fork" 按钮创建个人副本

#### 2. 创建分支
```bash
# 从主分支创建功能分支
git checkout -b feature/your-feature-name

# 或创建修复分支
git checkout -b fix/issue-description
```

#### 3. 开发功能
1. 编写代码
2. 添加测试
3. 更新文档
4. 确保代码通过所有检查

#### 4. 提交更改
```bash
# 添加更改
git add .

# 提交更改
git commit -m "feat: 添加新功能描述"

# 推送到远程仓库
git push origin feature/your-feature-name
```

#### 5. 创建 Pull Request
1. 访问你的 Fork 仓库
2. 点击 "New Pull Request"
3. 填写 PR 描述，说明更改内容和原因
4. 等待代码审查

### 代码审查标准

#### 必须满足的条件
- [ ] 代码通过所有测试
- [ ] 代码符合代码风格规范
- [ ] 添加了必要的测试
- [ ] 更新了相关文档
- [ ] 提交信息符合规范

#### 建议检查项
- [ ] 代码逻辑清晰
- [ ] 错误处理完善
- [ ] 性能考虑充分
- [ ] 向后兼容性
- [ ] 安全性考虑

### 开发工作流

#### 日常开发
```bash
# 1. 更新主分支
git checkout main
git pull origin main

# 2. 创建开发分支
git checkout -b feature/new-feature

# 3. 开发功能
# ... 编写代码 ...

# 4. 运行测试
pytest tests/

# 5. 代码检查
black src/
flake8 src/

# 6. 提交更改
git add .
git commit -m "feat: 描述功能"

# 7. 推送到远程
git push origin feature/new-feature
```

#### 代码审查流程
1. 创建 Pull Request
2. 等待 CI 检查通过
3. 等待至少一名核心开发者审查
4. 根据反馈修改代码
5. 审查通过后合并到主分支

## 发布流程

### 版本号规范
使用 [语义化版本](https://semver.org/)：
- **主版本号**: 不兼容的 API 修改
- **次版本号**: 向下兼容的功能性新增
- **修订号**: 向下兼容的问题修正

### 发布步骤

#### 1. 准备发布
```bash
# 更新版本号
# 在 setup.py 或 __version__.py 中更新版本

# 更新 CHANGELOG.md
# 添加新版本的变更记录

# 运行完整测试
pytest tests/ --cov=src --cov-report=html
```

#### 2. 创建发布分支
```bash
git checkout -b release/v1.0.0
git push origin release/v1.0.0
```

#### 3. 打包发布
```bash
# 构建包
python setup.py sdist bdist_wheel

# 检查包质量
twine check dist/*

# 上传到 PyPI
twine upload dist/*
```

#### 4. 创建 GitHub Release
1. 访问 GitHub Releases 页面
2. 点击 "Draft a new release"
3. 输入版本号（如 v1.0.0）
4. 添加发布说明
5. 上传构建的文件
6. 发布

### 持续集成
项目使用 GitHub Actions 进行持续集成：

#### 工作流文件
`.github/workflows/ci.yml`:
```yaml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-qt pytest-cov
      - name: Run tests
        run: pytest tests/ --cov=src --cov-report=xml
      - name: Upload