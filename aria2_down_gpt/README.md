# aria2_down_gpt

一个基于 aria2 的桌面下载器原型，支持：

- HTTP/HTTPS/FTP 等直链下载
- Magnet 磁力链接下载
- 软件启动时自动启动项目内置 `aria2c`
- 软件关闭时同步关闭自己启动的 `aria2c`
- 使用随机本地 RPC 端口，不连接系统里已有的 aria2
- 任务列表、进度、速度、大小、状态刷新
- 暂停、继续、删除任务
- 可选择下载目录
- 直链任务可设置连接数，默认 32

界面使用 Python 标准库 `tkinter`，后台通过 aria2 JSON-RPC 控制项目内置的 `aria2c`。

## 环境要求

- Python 3.10+
- 项目内置 aria2c

程序不会使用系统 PATH 里的 aria2。请把 aria2 可执行文件放到项目内：

```text
aria2_down_gpt/vendor/aria2/aria2c.exe
```

Windows 可以从 aria2 发布页下载压缩包，解压后把 `aria2c.exe` 放进上面的目录。

程序每次启动都会创建自己的 aria2 子进程，并选择一个随机可用的本地 RPC 端口。关闭软件窗口时，这个子进程会被同步关闭。

## 运行

在项目根目录执行：

```powershell
cd e:\lfz\code\Downloader\aria2_down_gpt
python .\main.py
```

也可以从总仓库根目录执行：

```powershell
python .\aria2_down_gpt\main.py
```

## 诊断 aria2

如果界面提示无法连接 RPC，先运行：

```powershell
cd e:\lfz\code\Downloader\aria2_down_gpt
python .\diagnose_aria2.py
```

它会打印当前使用的内置 `aria2c.exe` 路径、运行目录和启动失败原因。

aria2 的日志、session 和运行时配置会写到：

```text
aria2_down_gpt/runtime/
```

## 使用

1. 粘贴直链或磁力链接。
2. 选择保存目录。
3. 点击 `添加任务`。
4. 在任务列表里选择任务后，可以暂停、继续、删除。

直链下载默认使用更激进的 aria2 参数：

```text
split=32
max-connection-per-server=32
min-split-size=1M
file-allocation=none
```

如果某些服务器限制多连接，可以把界面里的 `直链连接数` 调低到 8 或 16。

支持的输入示例：

```text
https://example.com/file.zip
magnet:?xt=urn:btih:...
```

## 项目结构

```text
aria2_down_gpt/
  main.py
  requirements.txt
  config/
    aria2.conf
  scripts/
    start_aria2.bat
    start_aria2.sh
  src/
    core/
      aria2_client.py
      aria2_process.py
    gui/
      app.py
```

## 打包

```powershell
python -m pip install pyinstaller
python -m PyInstaller .\main.py --name Aria2DownGPT --onefile --windowed
```

生成文件：

```text
dist\Aria2DownGPT.exe
```

如果要把内置 aria2 一起打进 exe：

```powershell
python -m PyInstaller .\main.py --name Aria2DownGPT --onefile --windowed --add-binary ".\vendor\aria2\aria2c.exe;vendor\aria2"
```
