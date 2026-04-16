# aria2_downloader

基于 PyQt5 和 aria2c 的桌面下载管理器

## 功能特性

- 🚀 **多协议支持**：HTTP/HTTPS, FTP, SFTP, BitTorrent, Metalink
- 📊 **实时监控**：显示下载进度、速度、剩余时间
- ⏸️ **任务控制**：暂停、继续、取消、删除下载任务
- 📁 **队列管理**：支持并发下载和优先级设置
- 🎨 **美观界面**：现代化的 PyQt5 GUI 界面
- ⚙️ **配置灵活**：可自定义下载目录、速度限制等参数
- 🔄 **断点续传**：支持下载中断后继续下载

## 系统要求

- **Python**: 3.8 或更高版本
- **aria2c**: 需要单独安装（见安装说明）
- **操作系统**: Windows 10/11, macOS 10.15+, Linux

## 安装步骤

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 安装 aria2c

#### Windows
1. 从 [aria2 官方发布页面](https://github.com/aria2/aria2/releases) 下载最新版本
2. 解压并将 `aria2c.exe` 添加到系统 PATH 环境变量

#### macOS
```bash
brew install aria2
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt-get install aria2
```

#### Linux (Fedora/RHEL)
```bash
sudo dnf install aria2
```

### 3. 运行程序

```bash
python src/main.py
```

## 使用说明

### 添加下载任务
1. 点击工具栏的 "添加任务" 按钮
2. 输入下载链接（支持多个链接，每行一个）
3. 设置下载参数（可选）
4. 点击 "开始下载"

### 管理下载任务
- **暂停/继续**: 右键点击任务选择相应操作
- **取消下载**: 右键点击任务选择 "取消"
- **删除任务**: 右键点击任务选择 "删除"
- **清空已完成**: 工具栏 "清空已完成" 按钮

### 配置设置
1. 点击菜单栏 "设置" → "偏好设置"
2. 可以配置：
   - 默认下载目录
   - 最大并发任务数
   - 下载/上传速度限制
   - 代理设置
   - 界面主题

## 项目结构

```
aria2_downloader/
├── src/                          # 源代码
│   ├── core/                     # 核心功能模块
│   ├── gui/                      # GUI 界面模块
│   └── utils/                    # 工具函数
├── resources/                    # 资源文件
│   ├── icons/                    # 图标
│   ├── styles/                   # 样式表
│   └── translations/             # 多语言文件
├── config/                       # 配置文件
├── tests/                        # 单元测试
├── docs/                         # 文档
└── scripts/                      # 脚本文件
```

## 开发指南

### 环境设置
```bash
# 克隆项目
git clone <repository-url>
cd aria2_downloader

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 安装开发依赖
pip install -r requirements.txt
```

### 运行测试
```bash
pytest tests/
```

### 代码风格
```bash
# 格式化代码
black src/

# 检查代码质量
flake8 src/
```

## 打包发布

### 使用 PyInstaller 打包
```bash
pyinstaller --onefile --windowed --icon=resources/icons/app.ico src/main.py
```

### 创建安装程序
- Windows: 使用 Inno Setup 或 NSIS
- macOS: 使用 py2app 或 create-dmg
- Linux: 使用 deb 或 rpm 打包工具

## 贡献指南

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## 联系方式

如有问题或建议，请通过以下方式联系：
- 提交 [Issue](https://github.com/yourusername/aria2_downloader/issues)
- 发送邮件至：your.email@example.com

## 致谢

- [aria2](https://aria2.github.io/) - 强大的下载工具
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - Python GUI 框架
- 所有贡献者和用户