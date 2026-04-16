# aria2_downloader 项目结构规划

## 项目概述
基于 PyQt5 和 aria2c 的桌面下载管理器，提供美观的 GUI 界面和强大的下载功能。

## 目录结构
```
aria2_downloader/
├── src/                          # 源代码目录
│   ├── __init__.py
│   ├── main.py                   # 程序入口点
│   ├── core/                     # 核心功能模块
│   │   ├── __init__.py
│   │   ├── aria2_client.py       # aria2c RPC 客户端
│   │   ├── download_manager.py   # 下载管理器
│   │   ├── task_queue.py         # 下载任务队列
│   │   └── config_manager.py     # 配置管理
│   ├── gui/                      # GUI 界面模块
│   │   ├── __init__.py
│   │   ├── main_window.py        # 主窗口
│   │   ├── task_list.py          # 任务列表组件
│   │   ├── add_task_dialog.py    # 添加任务对话框
│   │   ├── settings_dialog.py    # 设置对话框
│   │   └── resources.py          # 资源文件（图标等）
│   └── utils/                    # 工具函数
│       ├── __init__.py
│       ├── file_utils.py         # 文件操作工具
│       ├── network_utils.py      # 网络工具
│       └── logger.py             # 日志工具
├── tests/                        # 测试目录
│   ├── __init__.py
│   ├── test_aria2_client.py
│   ├── test_download_manager.py
│   └── test_gui.py
├── resources/                    # 资源文件
│   ├── icons/                    # 图标文件
│   ├── styles/                   # QSS 样式文件
│   └── translations/             # 多语言翻译
├── docs/                         # 文档
│   ├── README.md
│   ├── INSTALL.md
│   └── API.md
├── scripts/                      # 脚本文件
│   ├── install_dependencies.sh   # 安装依赖脚本
│   └── start_aria2.sh           # 启动 aria2c 脚本
├── config/                       # 配置文件
│   ├── default_config.yaml
│   └── aria2.conf               # aria2c 配置文件
├── requirements.txt              # Python 依赖
├── setup.py                      # 安装脚本
└── README.md                     # 项目说明
```

## 核心功能模块设计

### 1. aria2_client.py
- 通过 JSON-RPC 与 aria2c 进程通信
- 支持添加、暂停、继续、删除下载任务
- 实时获取下载进度和状态
- 处理 aria2c 事件通知

### 2. download_manager.py
- 管理下载任务的生命周期
- 处理任务队列和并发控制
- 提供任务状态监控
- 处理下载错误和重试

### 3. GUI 组件
- **主窗口**：显示任务列表、进度条、速度信息
- **任务列表**：表格显示下载任务，支持排序和筛选
- **添加任务对话框**：支持 URL、批量添加、设置下载参数
- **设置对话框**：配置下载目录、并发数、速度限制等

## 技术栈
- **GUI 框架**: PyQt5/PySide6
- **下载引擎**: aria2c (通过 JSON-RPC)
- **配置管理**: YAML
- **日志系统**: Python logging
- **打包工具**: PyInstaller (可选)

## 依赖项
- Python 3.8+
- PyQt5 或 PySide6
- PyYAML
- requests (用于 HTTP 请求)
- psutil (用于系统监控)

## 下一步行动
1. 创建目录结构
2. 实现 aria2c 集成模块
3. 设计 PyQt GUI 界面
4. 实现核心下载管理功能
5. 添加配置管理
6. 编写文档和测试