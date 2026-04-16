# aria2_downloader 系统架构设计

## 系统概述
基于 PyQt5 和 aria2c 的桌面下载管理器，采用模块化设计，实现高内聚低耦合的架构。

## 架构图

```mermaid
graph TB
    subgraph "GUI 层"
        MW[主窗口 MainWindow]
        TL[任务列表 TaskList]
        ATD[添加任务对话框 AddTaskDialog]
        SD[设置对话框 SettingsDialog]
    end
    
    subgraph "业务逻辑层"
        DM[下载管理器 DownloadManager]
        TQ[任务队列 TaskQueue]
        CM[配置管理器 ConfigManager]
    end
    
    subgraph "服务层"
        AC[aria2 客户端 Aria2Client]
        FS[文件服务 FileService]
        NS[网络服务 NetworkService]
    end
    
    subgraph "外部依赖"
        A2[aria2c 进程]
        FSYS[文件系统]
        NET[网络]
    end
    
    MW --> DM
    TL --> DM
    ATD --> DM
    SD --> CM
    
    DM --> TQ
    DM --> AC
    DM --> CM
    
    AC --> A2
    FS --> FSYS
    NS --> NET
    
    CM --> FS
```

## 组件详细设计

### 1. aria2 客户端 (Aria2Client)
**职责**：
- 管理与 aria2c 进程的 JSON-RPC 通信
- 封装 aria2c API 调用
- 处理连接状态和错误恢复

**关键接口**：
```python
class Aria2Client:
    def connect(self, host: str, port: int, secret: str = None) -> bool
    def add_uri(self, uris: List[str], options: Dict = None) -> str
    def pause(self, gid: str) -> bool
    def unpause(self, gid: str) -> bool
    def remove(self, gid: str) -> bool
    def tell_status(self, gid: str) -> Dict
    def get_global_stat(self) -> Dict
    def get_active_downloads(self) -> List[Dict]
```

### 2. 下载管理器 (DownloadManager)
**职责**：
- 协调下载任务的生命周期
- 管理任务队列和并发控制
- 提供任务状态更新通知
- 处理错误和重试逻辑

**关键接口**：
```python
class DownloadManager:
    def add_task(self, url: str, options: Dict = None) -> str
    def pause_task(self, task_id: str) -> bool
    def resume_task(self, task_id: str) -> bool
    def remove_task(self, task_id: str, remove_files: bool = False) -> bool
    def get_task_status(self, task_id: str) -> Dict
    def get_all_tasks(self) -> List[Dict]
    def set_max_concurrent(self, count: int) -> None
    def set_speed_limit(self, limit: int) -> None
```

### 3. 任务队列 (TaskQueue)
**职责**：
- 管理待处理、进行中、已完成的任务
- 实现优先级队列
- 控制并发下载数量
- 提供任务状态持久化

### 4. 配置管理器 (ConfigManager)
**职责**：
- 管理应用程序配置
- 提供配置持久化（YAML/JSON）
- 处理用户设置
- 管理 aria2c 配置文件

### 5. GUI 组件

#### 主窗口 (MainWindow)
- 应用程序主界面
- 包含菜单栏、工具栏、状态栏
- 集成任务列表、进度显示、速度图表

#### 任务列表 (TaskList)
- 表格显示下载任务
- 支持排序、筛选、分组
- 实时更新进度和状态
- 提供右键菜单操作

#### 添加任务对话框 (AddTaskDialog)
- 支持单 URL 和多 URL 输入
- 提供下载参数设置（目录、文件名、分片数等）
- 支持从剪贴板导入
- 支持拖拽添加

#### 设置对话框 (SettingsDialog)
- 下载目录设置
- 网络设置（代理、速度限制）
- 界面主题设置
- aria2c 参数配置

## 数据流设计

### 添加下载任务流程
```
1. 用户在 GUI 输入 URL 和参数
2. AddTaskDialog 验证输入并生成任务选项
3. DownloadManager 接收任务并分配 ID
4. TaskQueue 将任务加入队列
5. Aria2Client 通过 JSON-RPC 发送到 aria2c
6. aria2c 开始下载并返回 GID
7. DownloadManager 定期轮询状态
8. GUI 通过信号/槽机制更新界面
```

### 状态更新流程
```
1. DownloadManager 启动定时器（每 1 秒）
2. 通过 Aria2Client 获取所有活动任务状态
3. 解析状态数据（进度、速度、剩余时间）
4. 通过 PyQt 信号发送状态更新
5. TaskList 接收信号并更新界面
6. 主窗口更新全局统计信息
```

## 线程模型
- **主线程**：GUI 事件循环，处理用户交互
- **工作线程**：下载状态轮询、文件操作、网络请求
- **aria2c 进程**：独立的下载进程，通过 RPC 通信

## 错误处理策略
1. **网络错误**：自动重试（可配置次数）
2. **aria2c 连接失败**：尝试重启进程
3. **磁盘空间不足**：暂停下载并通知用户
4. **任务冲突**：队列管理和冲突解决

## 配置存储
- **用户配置**：`~/.config/aria2_downloader/config.yaml`
- **aria2c 配置**：`~/.config/aria2_downloader/aria2.conf`
- **任务历史**：SQLite 数据库（可选）

## 扩展性考虑
1. **插件系统**：支持下载源插件（YouTube、Bilibili 等）
2. **主题系统**：支持自定义 QSS 样式
3. **多语言**：支持国际化
4. **云同步**：支持任务同步到云端

## 性能优化
1. **批量状态查询**：减少 RPC 调用次数
2. **增量更新**：只更新变化的 UI 元素
3. **内存管理**：及时释放完成的任务数据
4. **磁盘缓存**：缓存频繁访问的配置