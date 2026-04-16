#!/usr/bin/env python3
"""
A small PDM-style direct-link download manager.
"""

from __future__ import annotations

import os
import queue
import re
import shutil
import threading
import time
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import ProxyHandler, Request, build_opener, urlopen


CHUNK_SIZE = 1024 * 256
DEFAULT_SEGMENTS = 8
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/123.0.0.0 Safari/537.36"
)
DIRECT_OPENER = build_opener(ProxyHandler({}))


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return cleaned or "download.bin"


def filename_from_url(url: str) -> str:
    path = unquote(urlparse(url).path)
    name = Path(path).name
    return sanitize_filename(name) if name else "download.bin"


def filename_from_content_disposition(value: str | None) -> str | None:
    if not value:
        return None

    match = re.search(r"filename\*=([^']*)''([^;]+)", value, flags=re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(2).strip().strip('"')))

    match = re.search(r'filename="?([^";]+)"?', value, flags=re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(1).strip()))

    return None


def format_bytes(size: int | float | None) -> str:
    if size is None:
        return "未知"
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} TB"


def request(url: str, *, range_header: str | None = None, method: str = "GET") -> Request:
    headers = {
        "User-Agent": BROWSER_USER_AGENT,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Connection": "close",
    }
    if range_header:
        headers["Range"] = range_header
    return Request(url, headers=headers, method=method)


def candidate_urls(url: str) -> list[str]:
    parsed = urlparse(url)
    urls = [url]
    if parsed.scheme == "http":
        upgraded = parsed._replace(scheme="https").geturl()
        if upgraded not in urls:
            urls.append(upgraded)
    return urls


def open_response(
    urls: list[str],
    *,
    range_header: str | None = None,
    method: str = "GET",
    timeout: float = 30,
):
    last_error: Exception | None = None
    for url in urls:
        for opener in (None, DIRECT_OPENER):
            try:
                req = request(url, range_header=range_header, method=method)
                response = (
                    urlopen(req, timeout=timeout)
                    if opener is None
                    else opener.open(req, timeout=timeout)
                )
                response.effective_url = url
                return response
            except HTTPError as exc:
                last_error = exc
                if exc.code not in {403, 404, 429, 500, 502, 503, 504}:
                    break
            except (URLError, TimeoutError, OSError) as exc:
                last_error = exc

    if last_error:
        raise last_error
    raise RuntimeError("没有可用的下载地址")


@dataclass
class ProbeResult:
    filename: str
    size: int | None
    supports_ranges: bool


@dataclass
class Segment:
    index: int
    start: int
    end: int
    path: Path
    downloaded: int = 0

    @property
    def size(self) -> int:
        return self.end - self.start + 1


@dataclass
class DownloadJob:
    job_id: str
    url: str
    output_dir: Path
    segments_count: int
    timeout: float = 30
    filename: str = ""
    download_urls: list[str] = field(default_factory=list)
    effective_url: str = ""
    output_path: Path | None = None
    total_size: int | None = None
    supports_ranges: bool = False
    status: str = "等待中"
    error: str = ""
    worker_error: str = ""
    downloaded: int = 0
    started_at: float = 0
    last_bytes: int = 0
    last_tick: float = 0
    speed: float = 0
    stop_event: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)
    workers: list[threading.Thread] = field(default_factory=list)
    runner: threading.Thread | None = None

    @property
    def percent(self) -> float:
        if not self.total_size:
            return 0
        return min(self.downloaded / self.total_size * 100, 100)


class DownloadEngine:
    def __init__(self, events: queue.Queue[tuple[str, str, Any]]) -> None:
        self.events = events

    def start(self, job: DownloadJob) -> None:
        job.stop_event.clear()
        thread = threading.Thread(target=self._run_job, args=(job,), daemon=True)
        job.runner = thread
        thread.start()

    def pause(self, job: DownloadJob) -> None:
        job.stop_event.set()
        self._set_status(job, "正在暂停")

    def _emit(self, job: DownloadJob, event: str, payload: Any = None) -> None:
        self.events.put((job.job_id, event, payload))

    def _set_status(self, job: DownloadJob, status: str) -> None:
        job.status = status
        self._emit(job, "status", status)

    def _probe(self, job: DownloadJob) -> ProbeResult:
        size: int | None = None
        filename: str | None = None
        supports_ranges = False

        try:
            with open_response(
                job.download_urls,
                method="HEAD",
                timeout=job.timeout,
            ) as response:
                job.effective_url = getattr(response, "effective_url", job.url)
                filename = filename_from_content_disposition(
                    response.headers.get("Content-Disposition")
                )
                length = response.headers.get("Content-Length")
                size = int(length) if length and length.isdigit() else None
                supports_ranges = response.headers.get("Accept-Ranges", "").lower() == "bytes"
        except (HTTPError, URLError, TimeoutError, OSError):
            pass

        try:
            with open_response(
                job.download_urls,
                timeout=job.timeout,
                range_header="bytes=0-0",
            ) as response:
                job.effective_url = getattr(response, "effective_url", job.effective_url)
                filename = filename or filename_from_content_disposition(
                    response.headers.get("Content-Disposition")
                )
                content_range = response.headers.get("Content-Range", "")
                range_match = re.search(r"/(\d+)$", content_range)
                if range_match:
                    size = int(range_match.group(1))
                supports_ranges = getattr(response, "status", None) == 206
        except (HTTPError, URLError, TimeoutError, OSError):
            pass

        return ProbeResult(
            filename=filename or filename_from_url(job.url),
            size=size,
            supports_ranges=supports_ranges and bool(size),
        )

    def _run_job(self, job: DownloadJob) -> None:
        try:
            if not job.download_urls:
                job.download_urls = candidate_urls(job.url)
            self._set_status(job, "解析链接")
            probe = self._probe(job)
            job.filename = probe.filename
            job.total_size = probe.size
            job.supports_ranges = probe.supports_ranges
            job.output_dir.mkdir(parents=True, exist_ok=True)
            if job.output_path is None:
                job.output_path = self._unique_output_path(job.output_dir / job.filename)
            job.started_at = time.monotonic()
            job.last_tick = job.started_at
            job.last_bytes = job.downloaded
            job.speed = 0
            job.worker_error = ""
            self._emit(job, "metadata", None)

            if not job.supports_ranges:
                self._download_single(job)
                return

            try:
                self._download_segmented(job)
            except RuntimeError:
                if job.stop_event.is_set() and not job.worker_error:
                    raise
                self._set_status(job, "分段失败，切换单线程")
                job.stop_event.clear()
                job.worker_error = ""
                with job.lock:
                    job.downloaded = 0
                    job.last_bytes = 0
                    job.speed = 0
                self._download_single(job)
        except Exception as exc:
            job.error = str(exc)
            self._set_status(job, f"失败: {exc}")
        finally:
            self._emit(job, "done", None)

    def _unique_output_path(self, path: Path) -> Path:
        if not path.exists():
            return path

        stem = path.stem
        suffix = path.suffix
        parent = path.parent
        counter = 1
        while True:
            candidate = parent / f"{stem} ({counter}){suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def _parts_dir(self, output_path: Path) -> Path:
        return output_path.with_name(f".{output_path.name}.parts")

    def _make_segments(self, job: DownloadJob, parts_dir: Path) -> list[Segment]:
        assert job.total_size is not None
        count = max(1, min(job.segments_count, job.total_size))
        base = job.total_size // count
        segments: list[Segment] = []
        start = 0

        for index in range(count):
            extra = 1 if index < job.total_size % count else 0
            end = start + base + extra - 1
            path = parts_dir / f"part-{index:03d}"
            downloaded = min(path.stat().st_size, end - start + 1) if path.exists() else 0
            segments.append(Segment(index, start, end, path, downloaded))
            start = end + 1

        return segments

    def _download_segmented(self, job: DownloadJob) -> None:
        assert job.output_path is not None
        assert job.total_size is not None
        parts_dir = self._parts_dir(job.output_path)
        parts_dir.mkdir(parents=True, exist_ok=True)
        segments = self._make_segments(job, parts_dir)

        with job.lock:
            job.downloaded = sum(segment.downloaded for segment in segments)
        self._emit(job, "progress", None)
        self._set_status(job, f"下载中 ({len(segments)} 线程)")

        job.workers = [
            threading.Thread(
                target=self._download_segment,
                args=(job, segment),
                daemon=True,
            )
            for segment in segments
        ]
        for worker in job.workers:
            worker.start()
        for worker in job.workers:
            worker.join()

        if job.worker_error:
            raise RuntimeError(job.worker_error)

        if job.stop_event.is_set():
            self._set_status(job, "已暂停")
            return

        self._set_status(job, "合并文件")
        with job.output_path.open("wb") as output:
            for segment in segments:
                if not segment.path.exists() or segment.path.stat().st_size < segment.size:
                    raise RuntimeError("分段文件不完整，请继续下载")
                with segment.path.open("rb") as part:
                    shutil.copyfileobj(part, output, length=CHUNK_SIZE)

        shutil.rmtree(parts_dir, ignore_errors=True)
        with job.lock:
            job.downloaded = job.total_size
        self._emit(job, "progress", None)
        self._set_status(job, "已完成")

    def _download_segment(self, job: DownloadJob, segment: Segment) -> None:
        try:
            if segment.downloaded >= segment.size:
                return

            current_start = segment.start + segment.downloaded
            range_header = f"bytes={current_start}-{segment.end}"

            with open_response(
                job.download_urls,
                range_header=range_header,
                timeout=job.timeout,
            ) as response:
                job.effective_url = getattr(response, "effective_url", job.effective_url)
                if getattr(response, "status", None) != 206:
                    raise RuntimeError("服务器没有按分段请求返回数据")

                with segment.path.open("ab") as file:
                    while not job.stop_event.is_set():
                        chunk = response.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        file.write(chunk)
                        with job.lock:
                            segment.downloaded += len(chunk)
                            job.downloaded += len(chunk)
                            self._update_speed(job)
                        self._emit(job, "progress", None)
        except Exception as exc:
            with job.lock:
                if not job.worker_error:
                    job.worker_error = str(exc)
            job.stop_event.set()

    def _download_single(self, job: DownloadJob) -> None:
        assert job.output_path is not None
        part_path = job.output_path.with_suffix(job.output_path.suffix + ".part")
        resume_at = part_path.stat().st_size if part_path.exists() else 0
        range_header = f"bytes={resume_at}-" if resume_at else None
        self._set_status(job, "下载中")

        with job.lock:
            job.downloaded = resume_at
            job.last_bytes = resume_at
        self._emit(job, "progress", None)

        with open_response(
            job.download_urls,
            range_header=range_header,
            timeout=job.timeout,
        ) as response:
            job.effective_url = getattr(response, "effective_url", job.effective_url)
            if resume_at and getattr(response, "status", None) != 206:
                resume_at = 0
                with job.lock:
                    job.downloaded = 0
                    job.last_bytes = 0
                part_path.unlink(missing_ok=True)

            length = response.headers.get("Content-Length")
            if job.total_size is None and length and length.isdigit():
                job.total_size = resume_at + int(length)
                self._emit(job, "metadata", None)

            with part_path.open("ab" if resume_at else "wb") as file:
                while not job.stop_event.is_set():
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    file.write(chunk)
                    with job.lock:
                        job.downloaded += len(chunk)
                        self._update_speed(job)
                    self._emit(job, "progress", None)

        if job.stop_event.is_set():
            self._set_status(job, "已暂停")
            return

        part_path.replace(job.output_path)
        self._set_status(job, "已完成")

    def _update_speed(self, job: DownloadJob) -> None:
        now = time.monotonic()
        elapsed = now - job.last_tick
        if elapsed < 0.3:
            return
        delta = job.downloaded - job.last_bytes
        job.speed = delta / elapsed
        job.last_tick = now
        job.last_bytes = job.downloaded


class DownloaderApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("直链下载器")
        self.geometry("920x560")
        self.minsize(760, 460)

        self.events: queue.Queue[tuple[str, str, Any]] = queue.Queue()
        self.engine = DownloadEngine(self.events)
        self.jobs: dict[str, DownloadJob] = {}
        self.next_id = 1

        self.url_var = tk.StringVar()
        self.dir_var = tk.StringVar(value=str(Path.cwd() / "downloads"))
        self.segments_var = tk.IntVar(value=DEFAULT_SEGMENTS)

        self._build_ui()
        self.after(200, self._process_events)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)

        input_row = ttk.Frame(root)
        input_row.pack(fill=tk.X)
        ttk.Label(input_row, text="直链").pack(side=tk.LEFT)
        url_entry = ttk.Entry(input_row, textvariable=self.url_var)
        url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))
        url_entry.focus_set()
        ttk.Button(input_row, text="粘贴", command=self._paste_url).pack(side=tk.LEFT)

        options_row = ttk.Frame(root)
        options_row.pack(fill=tk.X, pady=(10, 12))
        ttk.Label(options_row, text="保存到").pack(side=tk.LEFT)
        ttk.Entry(options_row, textvariable=self.dir_var).pack(
            side=tk.LEFT,
            fill=tk.X,
            expand=True,
            padx=(8, 8),
        )
        ttk.Button(options_row, text="选择", command=self._choose_dir).pack(side=tk.LEFT)
        ttk.Label(options_row, text="线程").pack(side=tk.LEFT, padx=(16, 4))
        ttk.Spinbox(
            options_row,
            from_=1,
            to=32,
            width=5,
            textvariable=self.segments_var,
        ).pack(side=tk.LEFT)
        ttk.Button(options_row, text="添加并开始", command=self._add_job).pack(
            side=tk.LEFT,
            padx=(12, 0),
        )

        columns = ("name", "status", "progress", "speed", "size", "action", "path")
        self.tree = ttk.Treeview(
            root,
            columns=columns,
            show="headings",
            height=14,
            selectmode="extended",
        )
        headings = {
            "name": ("文件名", 210),
            "status": ("状态", 140),
            "progress": ("进度", 90),
            "speed": ("速度", 90),
            "size": ("大小", 100),
            "action": ("操作", 90),
            "path": ("保存路径", 240),
        }
        for column, (label, width) in headings.items():
            self.tree.heading(column, text=label)
            self.tree.column(column, width=width, anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<Button-1>", self._handle_tree_click)

        controls = ttk.Frame(root)
        controls.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(controls, text="继续所选", command=self._resume_selected).pack(side=tk.LEFT)
        ttk.Button(controls, text="暂停所选", command=self._pause_selected).pack(
            side=tk.LEFT,
            padx=(8, 0),
        )
        ttk.Button(controls, text="删除所选", command=self._delete_selected).pack(
            side=tk.LEFT,
            padx=(8, 0),
        )
        ttk.Button(controls, text="打开目录", command=self._open_selected_dir).pack(
            side=tk.LEFT,
            padx=(8, 0),
        )
        ttk.Button(controls, text="复制状态", command=self._copy_status).pack(
            side=tk.LEFT,
            padx=(8, 0),
        )

        self.status_var = tk.StringVar(value="准备就绪")
        ttk.Label(root, textvariable=self.status_var, anchor=tk.W).pack(
            fill=tk.X,
            pady=(10, 0),
        )

    def _paste_url(self) -> None:
        try:
            self.url_var.set(self.clipboard_get().strip())
        except tk.TclError:
            pass

    def _choose_dir(self) -> None:
        directory = filedialog.askdirectory(initialdir=self.dir_var.get() or str(Path.cwd()))
        if directory:
            self.dir_var.set(directory)

    def _add_job(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("缺少直链", "请先粘贴一个下载直链。")
            return
        if urlparse(url).scheme not in {"http", "https"}:
            messagebox.showwarning("链接不可用", "目前支持 http 和 https 直链。")
            return

        try:
            segments = int(self.segments_var.get())
        except tk.TclError:
            segments = DEFAULT_SEGMENTS
        segments = max(1, min(32, segments))

        job_id = str(self.next_id)
        self.next_id += 1
        job = DownloadJob(
            job_id=job_id,
            url=url,
            output_dir=Path(self.dir_var.get()).expanduser(),
            segments_count=segments,
            filename=filename_from_url(url),
        )
        self.jobs[job_id] = job
        self.tree.insert(
            "",
            tk.END,
            iid=job_id,
            values=(
                job.filename,
                job.status,
                "0.00%",
                "-",
                "-",
                self._action_text(job),
                str(job.output_dir),
            ),
        )
        self.status_var.set(f"已添加: {job.filename}")
        self.engine.start(job)

    def _selected_jobs(self) -> list[DownloadJob]:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("未选择任务", "请先选择一个下载任务。")
            return []
        return [self.jobs[job_id] for job_id in selection if job_id in self.jobs]

    def _selected_job(self) -> DownloadJob | None:
        jobs = self._selected_jobs()
        return jobs[0] if jobs else None

    def _pause_selected(self) -> None:
        for job in self._selected_jobs():
            self._pause_job(job)

    def _resume_selected(self) -> None:
        for job in self._selected_jobs():
            self._resume_job(job)

    def _pause_job(self, job: DownloadJob) -> None:
        if job.status.startswith("下载中"):
            self.engine.pause(job)

    def _resume_job(self, job: DownloadJob) -> None:
        if job.status in {"已完成", "解析链接", "合并文件", "正在暂停"}:
            return
        if job.status.startswith("下载中"):
            return
        self.engine.start(job)

    def _toggle_job(self, job: DownloadJob) -> None:
        if job.status.startswith("下载中"):
            self._pause_job(job)
        else:
            self._resume_job(job)

    def _handle_tree_click(self, event: tk.Event) -> None:
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell":
            return

        column = self.tree.identify_column(event.x)
        row_id = self.tree.identify_row(event.y)
        if not row_id or column != "#6":
            return

        job = self.jobs.get(row_id)
        if not job:
            return

        self._toggle_job(job)
        return "break"

    def _delete_selected(self) -> None:
        jobs = self._selected_jobs()
        if not jobs:
            return

        active_jobs = [job for job in jobs if self._is_active(job)]
        if active_jobs:
            if not messagebox.askyesno(
                "删除下载任务",
                f"有 {len(active_jobs)} 个任务仍在下载或暂停中。删除前会先停止它们，确定继续吗？",
            ):
                return

        delete_files = self._ask_delete_mode(len(jobs))
        if delete_files is None:
            return
        for job in jobs:
            self._stop_job_for_delete(job)
            if delete_files:
                self._delete_job_files(job)
            self.jobs.pop(job.job_id, None)
            if self.tree.exists(job.job_id):
                self.tree.delete(job.job_id)

        action = "记录和文件" if delete_files else "记录"
        self.status_var.set(f"已删除 {len(jobs)} 个任务的{action}")

    def _stop_job_for_delete(self, job: DownloadJob) -> None:
        job.stop_event.set()
        for worker in job.workers:
            if worker.is_alive():
                worker.join(timeout=0.5)
        if job.runner and job.runner.is_alive() and job.runner is not threading.current_thread():
            job.runner.join(timeout=1.5)

    def _ask_delete_mode(self, count: int) -> bool | None:
        dialog = tk.Toplevel(self)
        dialog.title("删除下载任务")
        dialog.transient(self)
        dialog.resizable(False, False)

        result: dict[str, bool | None] = {"value": None}

        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            frame,
            text=f"已选择 {count} 个任务。要怎么删除？",
        ).pack(anchor=tk.W)
        ttk.Label(
            frame,
            text="删除文件会同时移除已完成文件、.part 文件和分段临时目录。",
            foreground="#555555",
        ).pack(anchor=tk.W, pady=(6, 0))

        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X, pady=(18, 0))

        def choose(value: bool | None) -> None:
            result["value"] = value
            dialog.destroy()

        ttk.Button(buttons, text="取消", command=lambda: choose(None)).pack(side=tk.RIGHT)
        ttk.Button(
            buttons,
            text="删除记录和文件",
            command=lambda: choose(True),
        ).pack(side=tk.RIGHT, padx=(0, 8))
        ttk.Button(
            buttons,
            text="只删除记录",
            command=lambda: choose(False),
        ).pack(side=tk.RIGHT, padx=(0, 8))

        dialog.protocol("WM_DELETE_WINDOW", lambda: choose(None))
        dialog.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - dialog.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        dialog.grab_set()
        self.wait_window(dialog)
        return result["value"]

    def _is_active(self, job: DownloadJob) -> bool:
        return (
            job.status.startswith("下载中")
            or job.status in {"解析链接", "合并文件", "正在暂停", "等待中"}
        )

    def _delete_job_files(self, job: DownloadJob) -> None:
        paths: list[Path] = []
        if job.output_path:
            paths.append(job.output_path)
            paths.append(job.output_path.with_suffix(job.output_path.suffix + ".part"))
            paths.append(self.engine._parts_dir(job.output_path))

        for path in paths:
            try:
                if path.is_dir():
                    shutil.rmtree(path, ignore_errors=True)
                else:
                    path.unlink(missing_ok=True)
            except OSError:
                pass

    def _open_selected_dir(self) -> None:
        job = self._selected_job()
        if not job:
            return
        path = job.output_path.parent if job.output_path else job.output_dir
        path.mkdir(parents=True, exist_ok=True)
        os.startfile(path)

    def _copy_status(self) -> None:
        job = self._selected_job()
        if not job:
            return
        text = (
            f"{job.filename}\n"
            f"{job.status}\n"
            f"{job.percent:.2f}% "
            f"{format_bytes(job.downloaded)}/{format_bytes(job.total_size)}"
        )
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status_var.set("状态已复制")

    def _process_events(self) -> None:
        while True:
            try:
                job_id, event, _payload = self.events.get_nowait()
            except queue.Empty:
                break
            job = self.jobs.get(job_id)
            if not job:
                continue
            if event in {"metadata", "progress", "status", "done"}:
                self._refresh_row(job)

        self.after(200, self._process_events)

    def _refresh_row(self, job: DownloadJob) -> None:
        if not self.tree.exists(job.job_id):
            return
        path = str(job.output_path or job.output_dir)
        progress = f"{job.percent:.2f}%" if job.total_size else format_bytes(job.downloaded)
        speed = f"{format_bytes(job.speed)}/s" if job.speed else "-"
        size = format_bytes(job.total_size)
        self.tree.item(
            job.job_id,
            values=(
                job.filename,
                job.status,
                progress,
                speed,
                size,
                self._action_text(job),
                path,
            ),
        )
        self.status_var.set(job.status)

    def _action_text(self, job: DownloadJob) -> str:
        if job.status.startswith("下载中"):
            return "暂停"
        if job.status in {"已完成", "解析链接", "合并文件", "正在暂停"}:
            return "-"
        return "继续"


def main() -> None:
    app = DownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
