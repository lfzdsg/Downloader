# 直链下载器

这是一个偏 PDM 体验的直链下载器原型：保留命令行版本，同时新增了图形界面版本。

## 图形界面

```powershell
python .\gui_downloader.py
```

功能：

- 粘贴 http/https 直链后添加下载任务
- 自动识别文件名
- 支持多线程分段下载
- 服务器支持 Range 时可暂停后继续
- 使用浏览器风格请求头，遇到代理 502 等问题会自动尝试直连
- 任务列表显示状态、进度、速度、大小和保存路径
- 每个任务行内可直接暂停或继续
- 支持多选任务后批量暂停、继续或删除
- 删除任务时可选择只删除记录，或同时删除已下载文件和临时文件
- 可选择保存目录、打开下载目录

## 命令行

```powershell
python .\downloader.py "https://example.com/file.zip"
```

指定输出文件：

```powershell
python .\downloader.py "https://example.com/file.zip" -o ".\downloads\file.zip"
```

指定输出目录：

```powershell
python .\downloader.py "https://example.com/file.zip" -d ".\downloads"
```

重新下载并覆盖已有文件：

```powershell
python .\downloader.py "https://example.com/file.zip" --overwrite
```

## 说明

直链需要服务器允许直接访问。如果链接需要登录、Cookie、防盗链 Header，或者只是网页播放地址，后续需要再加请求头/Cookie 配置或浏览器接管能力。
