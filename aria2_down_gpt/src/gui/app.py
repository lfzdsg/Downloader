from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any
from urllib.parse import urlparse

from core.aria2_client import Aria2Client, Aria2RpcError
from core.aria2_process import Aria2Process


def format_bytes(value: int | str | None) -> str:
    try:
        size = float(value or 0)
    except (TypeError, ValueError):
        size = 0
    units = ("B", "KB", "MB", "GB", "TB")
    for unit in units:
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} TB"


def format_speed(value: int | str | None) -> str:
    return f"{format_bytes(value)}/s"


def status_text(status: str) -> str:
    mapping = {
        "active": "下载中",
        "waiting": "等待中",
        "paused": "已暂停",
        "complete": "已完成",
        "error": "失败",
        "removed": "已删除",
    }
    return mapping.get(status, status or "未知")


def infer_name(status: dict[str, Any], fallback: str) -> str:
    files = status.get("files") or []
    if files:
        path = files[0].get("path") or ""
        if path:
            return Path(path).name or fallback
        uris = files[0].get("uris") or []
        if uris:
            uri = uris[0].get("uri", "")
            name = Path(urlparse(uri).path).name
            if name:
                return name
    return fallback


@dataclass
class TaskRecord:
    gid: str
    source: str
    name: str


class Aria2DownloaderApp(tk.Tk):
    def __init__(self, project_root: Path) -> None:
        super().__init__()
        self.project_root = project_root
        self.title("Aria2 Down GPT")
        self.geometry("980x600")
        self.minsize(820, 480)

        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.tasks: dict[str, TaskRecord] = {}
        self.process = Aria2Process(project_root)
        self.client = Aria2Client(port=self.process.port)

        self.url_var = tk.StringVar()
        self.dir_var = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.connections_var = tk.IntVar(value=32)
        self.rpc_status_var = tk.StringVar(value="正在连接 aria2...")
        self.status_var = tk.StringVar(value="准备就绪")

        self._build_ui()
        self._connect_aria2_async()
        self.after(300, self._poll_events)
        self.after(1000, self._refresh_loop)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=16)
        root.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(root)
        top.pack(fill=tk.X)
        ttk.Label(top, textvariable=self.rpc_status_var).pack(side=tk.LEFT)
        ttk.Button(top, text="重连 aria2", command=self._connect_aria2_async).pack(side=tk.RIGHT)

        input_row = ttk.Frame(root)
        input_row.pack(fill=tk.X, pady=(12, 8))
        ttk.Label(input_row, text="链接").pack(side=tk.LEFT)
        entry = ttk.Entry(input_row, textvariable=self.url_var)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))
        entry.focus_set()
        ttk.Button(input_row, text="粘贴", command=self._paste).pack(side=tk.LEFT)
        ttk.Button(input_row, text="添加任务", command=self._add_task).pack(side=tk.LEFT, padx=(8, 0))

        dir_row = ttk.Frame(root)
        dir_row.pack(fill=tk.X, pady=(0, 12))
        ttk.Label(dir_row, text="保存到").pack(side=tk.LEFT)
        ttk.Entry(dir_row, textvariable=self.dir_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8))
        ttk.Button(dir_row, text="选择目录", command=self._choose_dir).pack(side=tk.LEFT)
        ttk.Label(dir_row, text="直链连接数").pack(side=tk.LEFT, padx=(12, 4))
        ttk.Spinbox(
            dir_row,
            from_=1,
            to=64,
            width=5,
            textvariable=self.connections_var,
        ).pack(side=tk.LEFT)

        columns = ("name", "status", "progress", "down", "up", "peers", "size", "gid")
        self.tree = ttk.Treeview(root, columns=columns, show="headings", selectmode="extended")
        headings = {
            "name": ("任务", 260),
            "status": ("状态", 90),
            "progress": ("进度", 90),
            "down": ("下载速度", 100),
            "up": ("上传速度", 100),
            "peers": ("连接", 70),
            "size": ("大小", 110),
            "gid": ("GID", 130),
        }
        for key, (text, width) in headings.items():
            self.tree.heading(key, text=text)
            self.tree.column(key, width=width, anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True)

        controls = ttk.Frame(root)
        controls.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(controls, text="暂停所选", command=self._pause_selected).pack(side=tk.LEFT)
        ttk.Button(controls, text="继续所选", command=self._resume_selected).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="删除所选", command=self._remove_selected).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="打开目录", command=self._open_dir).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="刷新", command=self._refresh_tasks).pack(side=tk.LEFT, padx=(8, 0))

        ttk.Label(root, textvariable=self.status_var, anchor=tk.W).pack(fill=tk.X, pady=(10, 0))

    def _connect_aria2_async(self) -> None:
        self.rpc_status_var.set("正在连接 aria2...")
        threading.Thread(target=self._connect_aria2_worker, daemon=True).start()

    def _connect_aria2_worker(self) -> None:
        ok, message = self.process.ensure_running()
        self.events.put(("rpc", (ok, message)))

    def _paste(self) -> None:
        try:
            self.url_var.set(self.clipboard_get().strip())
        except tk.TclError:
            pass

    def _choose_dir(self) -> None:
        directory = filedialog.askdirectory(initialdir=self.dir_var.get() or str(Path.home()))
        if directory:
            self.dir_var.set(directory)

    def _add_task(self) -> None:
        source = self.url_var.get().strip()
        if not source:
            messagebox.showwarning("缺少链接", "请先输入直链或磁力链接。")
            return
        if not self._is_supported_source(source):
            messagebox.showwarning("链接不支持", "请输入 http/https/ftp 直链或 magnet 磁力链接。")
            return

        options = self._build_task_options(source)
        threading.Thread(target=self._add_task_worker, args=(source, options), daemon=True).start()

    def _build_task_options(self, source: str) -> dict[str, str]:
        options = {"dir": self.dir_var.get().strip() or str(Path.home() / "Downloads")}
        if source.startswith("magnet:?"):
            return options

        try:
            connections = int(self.connections_var.get())
        except tk.TclError:
            connections = 32
        connections = max(1, min(64, connections))

        options.update(
            {
                "split": str(connections),
                "max-connection-per-server": str(connections),
                "min-split-size": "1M",
                "file-allocation": "none",
            }
        )
        return options

    def _add_task_worker(self, source: str, options: dict[str, str]) -> None:
        try:
            gid = self.client.add_uri(source, options)
            self.events.put(("added", (gid, source)))
        except Aria2RpcError as exc:
            self.events.put(("error", f"添加任务失败: {exc}"))

    def _is_supported_source(self, source: str) -> bool:
        if source.startswith("magnet:?"):
            return True
        scheme = urlparse(source).scheme.lower()
        return scheme in {"http", "https", "ftp", "sftp"}

    def _selected_gids(self) -> list[str]:
        selection = list(self.tree.selection())
        if not selection:
            messagebox.showinfo("未选择任务", "请先选择一个任务。")
        return selection

    def _pause_selected(self) -> None:
        for gid in self._selected_gids():
            threading.Thread(target=self._control_worker, args=("pause", gid), daemon=True).start()

    def _resume_selected(self) -> None:
        for gid in self._selected_gids():
            threading.Thread(target=self._control_worker, args=("unpause", gid), daemon=True).start()

    def _remove_selected(self) -> None:
        gids = self._selected_gids()
        if not gids:
            return
        if not messagebox.askyesno("删除任务", f"确定从 aria2 删除 {len(gids)} 个任务记录吗？"):
            return
        for gid in gids:
            threading.Thread(target=self._control_worker, args=("remove", gid), daemon=True).start()

    def _control_worker(self, action: str, gid: str) -> None:
        try:
            if action == "pause":
                self.client.pause(gid)
            elif action == "unpause":
                self.client.unpause(gid)
            elif action == "remove":
                self.client.remove(gid)
            self.events.put(("refresh", None))
        except Aria2RpcError as exc:
            self.events.put(("error", str(exc)))

    def _open_dir(self) -> None:
        directory = Path(self.dir_var.get()).expanduser()
        directory.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(directory)
        else:
            messagebox.showinfo("下载目录", str(directory))

    def _refresh_tasks(self) -> None:
        threading.Thread(target=self._refresh_worker, daemon=True).start()

    def _refresh_loop(self) -> None:
        self._refresh_tasks()
        self.after(1000, self._refresh_loop)

    def _refresh_worker(self) -> None:
        try:
            statuses: list[dict[str, Any]] = []
            statuses.extend(self.client.tell_active())
            statuses.extend(self.client.tell_waiting(0, 100))
            statuses.extend(self.client.tell_stopped(0, 100))
            self.events.put(("statuses", statuses))
        except Aria2RpcError as exc:
            self.events.put(("rpc", (False, str(exc))))

    def _poll_events(self) -> None:
        while True:
            try:
                event, payload = self.events.get_nowait()
            except queue.Empty:
                break

            if event == "rpc":
                ok, message = payload
                self.rpc_status_var.set(message)
                if not ok:
                    self.status_var.set("aria2 未连接")
            elif event == "added":
                gid, source = payload
                self.tasks[gid] = TaskRecord(gid=gid, source=source, name=self._fallback_name(source))
                self._ensure_row(gid)
                self.url_var.set("")
                self.status_var.set(f"已添加任务: {gid}")
                self._refresh_tasks()
            elif event == "statuses":
                self._apply_statuses(payload)
            elif event == "refresh":
                self._refresh_tasks()
            elif event == "error":
                self.status_var.set(payload)

        self.after(300, self._poll_events)

    def _apply_statuses(self, statuses: list[dict[str, Any]]) -> None:
        seen: set[str] = set()
        for status in statuses:
            gid = status.get("gid")
            if not gid:
                continue
            seen.add(gid)
            if gid not in self.tasks:
                self.tasks[gid] = TaskRecord(gid=gid, source="", name=gid)
            record = self.tasks[gid]
            record.name = infer_name(status, record.name)
            self._ensure_row(gid)
            self._update_row(gid, status)

        self.rpc_status_var.set("aria2 已连接")

    def _ensure_row(self, gid: str) -> None:
        if self.tree.exists(gid):
            return
        record = self.tasks[gid]
        self.tree.insert("", tk.END, iid=gid, values=(record.name, "等待中", "0.00%", "-", "-", "-", "-", gid))

    def _update_row(self, gid: str, status: dict[str, Any]) -> None:
        record = self.tasks[gid]
        total = int(status.get("totalLength") or 0)
        completed = int(status.get("completedLength") or 0)
        progress = f"{completed / total * 100:.2f}%" if total else "0.00%"
        peers = status.get("connections") or status.get("numSeeders") or "-"
        if status.get("status") == "error":
            state = f"失败: {status.get('errorMessage') or status.get('errorCode') or ''}"
        else:
            state = status_text(status.get("status", ""))

        self.tree.item(
            gid,
            values=(
                record.name,
                state,
                progress,
                format_speed(status.get("downloadSpeed")),
                format_speed(status.get("uploadSpeed")),
                peers,
                f"{format_bytes(completed)}/{format_bytes(total)}",
                gid,
            ),
        )

    def _fallback_name(self, source: str) -> str:
        if source.startswith("magnet:?"):
            return "磁力任务"
        name = Path(urlparse(source).path).name
        return name or source

    def _on_close(self) -> None:
        self.process.stop_owned_process()
        self.destroy()
