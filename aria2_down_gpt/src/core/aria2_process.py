from __future__ import annotations

import subprocess
import sys
import time
import socket
from dataclasses import dataclass
from pathlib import Path

from .aria2_client import Aria2Client, Aria2RpcError


@dataclass
class Aria2Process:
    project_root: Path
    host: str = "127.0.0.1"
    port: int = 0
    secret: str = ""

    def __post_init__(self) -> None:
        if self.port <= 0:
            self.port = self._pick_free_port()
        self.process: subprocess.Popen[str] | None = None
        self.config_template_path = self.project_root / "config" / "aria2.conf"
        self.runtime_dir = self._runtime_dir()
        self.config_path = self.runtime_dir / "aria2.conf"
        self.log_path = self.runtime_dir / "aria2.log"
        self.session_path = self.runtime_dir / "aria2.session"

    def ensure_running(self) -> tuple[bool, str]:
        client = Aria2Client(self.host, self.port, self.secret, timeout=2)
        if self.process and self.process.poll() is None:
            try:
                version = client.get_version()
                return True, f"私有 aria2 已运行 {version.get('version', '')}，端口 {self.port}"
            except Aria2RpcError:
                self.stop_owned_process()

        aria2c = self._find_aria2c()
        if not aria2c:
            return False, "未找到内置 aria2c，请把 aria2c.exe 放到 vendor/aria2 目录"

        try:
            self._prepare_runtime_config()
        except OSError as exc:
            return False, f"准备 aria2 运行目录失败: {exc}"

        command = [
            aria2c,
            f"--conf-path={self.config_path}",
            "--enable-rpc=true",
            f"--rpc-listen-port={self.port}",
        ]
        if self.secret:
            command.append(f"--rpc-secret={self.secret}")

        creationflags = 0
        if sys.platform.startswith("win"):
            creationflags = subprocess.CREATE_NO_WINDOW

        self.process = subprocess.Popen(
            command,
            cwd=str(self.runtime_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=creationflags,
        )

        deadline = time.monotonic() + 8
        last_error = ""
        while time.monotonic() < deadline:
            try:
                version = client.get_version()
                return True, f"已启动私有 aria2 {version.get('version', '')}，端口 {self.port}"
            except Aria2RpcError as exc:
                last_error = str(exc)
                time.sleep(0.3)

        process_error = self._read_process_error()
        log_error = self._read_log_tail()
        details = process_error or log_error or last_error
        return False, f"aria2 启动失败: {details}"

    def stop_owned_process(self) -> None:
        if not self.process:
            return
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()

    def _find_aria2c(self) -> str | None:
        names = ["aria2c.exe", "aria2c"] if sys.platform.startswith("win") else ["aria2c"]
        search_dirs = [
            self.project_root / "vendor" / "aria2",
            self.project_root,
        ]

        for directory in search_dirs:
            for name in names:
                candidate = directory / name
                if candidate.exists():
                    return str(candidate)

        return None

    def _pick_free_port(self) -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((self.host, 0))
            return int(sock.getsockname()[1])

    def _runtime_dir(self) -> Path:
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve().parent / "runtime"
        return self.project_root / "runtime"

    def _prepare_runtime_config(self) -> None:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.session_path.touch(exist_ok=True)

        if self.config_template_path.exists():
            config = self.config_template_path.read_text(encoding="utf-8")
        else:
            config = ""

        overrides = {
            "dir": str(Path.home() / "Downloads"),
            "save-session": str(self.session_path),
            "input-file": str(self.session_path),
            "log": str(self.log_path),
            "enable-rpc": "true",
            "rpc-listen-all": "false",
            "rpc-listen-port": str(self.port),
        }
        if self.secret:
            overrides["rpc-secret"] = self.secret
        config = self._apply_config_overrides(config, overrides)
        self.config_path.write_text(config, encoding="utf-8")

    def _apply_config_overrides(self, config: str, overrides: dict[str, str]) -> str:
        seen: set[str] = set()
        lines: list[str] = []
        for line in config.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                lines.append(line)
                continue

            key = stripped.split("=", 1)[0].strip()
            if key == "rpc-secret" and not self.secret:
                continue
            if key in overrides:
                lines.append(f"{key}={overrides[key]}")
                seen.add(key)
            else:
                lines.append(line)

        for key, value in overrides.items():
            if key not in seen:
                lines.append(f"{key}={value}")

        return "\n".join(lines) + "\n"

    def _read_process_error(self) -> str:
        if not self.process or self.process.poll() is None:
            return ""
        try:
            stdout, stderr = self.process.communicate(timeout=0.2)
        except subprocess.TimeoutExpired:
            return ""
        return "\n".join(part.strip() for part in (stderr, stdout) if part and part.strip())

    def _read_log_tail(self) -> str:
        if not self.log_path.exists():
            return ""
        try:
            lines = self.log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return ""
        return "\n".join(lines[-8:])
