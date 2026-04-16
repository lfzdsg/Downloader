from __future__ import annotations

import json
import itertools
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class Aria2RpcError(RuntimeError):
    pass


@dataclass
class Aria2Client:
    host: str = "127.0.0.1"
    port: int = 6800
    secret: str = ""
    timeout: float = 10

    def __post_init__(self) -> None:
        self.rpc_url = f"http://{self.host}:{self.port}/jsonrpc"
        self._ids = itertools.count(1)

    def call(self, method: str, params: list[Any] | None = None) -> Any:
        if params is None:
            params = []
        if self.secret:
            params = [f"token:{self.secret}", *params]

        payload = {
            "jsonrpc": "2.0",
            "id": str(next(self._ids)),
            "method": method,
            "params": params,
        }
        data = json.dumps(payload).encode("utf-8")
        request = Request(
            self.rpc_url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except HTTPError as exc:
            raise Aria2RpcError(f"HTTP {exc.code}: {exc.reason}") from exc
        except URLError as exc:
            raise Aria2RpcError(f"无法连接 aria2 RPC: {exc.reason}") from exc
        except TimeoutError as exc:
            raise Aria2RpcError("aria2 RPC 请求超时") from exc

        result = json.loads(body)
        if result.get("error"):
            error = result["error"]
            raise Aria2RpcError(error.get("message", "aria2 RPC error"))
        return result.get("result")

    def get_version(self) -> dict[str, Any]:
        return self.call("aria2.getVersion")

    def add_uri(self, uri: str, options: dict[str, str] | None = None) -> str:
        return self.call("aria2.addUri", [[uri], options or {}])

    def pause(self, gid: str) -> bool:
        return self.call("aria2.pause", [gid]) == gid

    def unpause(self, gid: str) -> bool:
        return self.call("aria2.unpause", [gid]) == gid

    def remove(self, gid: str) -> bool:
        try:
            return self.call("aria2.remove", [gid]) == gid
        except Aria2RpcError:
            return self.call("aria2.removeDownloadResult", [gid]) == "OK"

    def remove_download_result(self, gid: str) -> bool:
        return self.call("aria2.removeDownloadResult", [gid]) == "OK"

    def tell_status(self, gid: str) -> dict[str, Any]:
        keys = [
            "gid",
            "status",
            "totalLength",
            "completedLength",
            "downloadSpeed",
            "uploadSpeed",
            "connections",
            "numSeeders",
            "seeder",
            "dir",
            "files",
            "errorCode",
            "errorMessage",
        ]
        return self.call("aria2.tellStatus", [gid, keys])

    def tell_active(self) -> list[dict[str, Any]]:
        return self.call("aria2.tellActive")

    def tell_waiting(self, offset: int = 0, count: int = 100) -> list[dict[str, Any]]:
        return self.call("aria2.tellWaiting", [offset, count])

    def tell_stopped(self, offset: int = 0, count: int = 100) -> list[dict[str, Any]]:
        return self.call("aria2.tellStopped", [offset, count])
