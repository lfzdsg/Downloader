from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from core.aria2_client import Aria2Client, Aria2RpcError
from core.aria2_process import Aria2Process


def main() -> int:
    process = Aria2Process(ROOT)
    aria2c = process._find_aria2c()
    print(f"Project root: {ROOT}")
    print(f"aria2c: {aria2c or 'NOT FOUND'}")
    print(f"Runtime dir: {process.runtime_dir}")

    try:
        ok, message = process.ensure_running()
        print(message)
        if not ok:
            print(f"Log file: {process.log_path}")
            return 1

        try:
            version = Aria2Client(port=process.port).get_version()
            print(f"RPC OK: aria2 {version.get('version', '')}")
        except Aria2RpcError as exc:
            print(f"RPC failed: {exc}")
            return 1

        return 0
    finally:
        process.stop_owned_process()


if __name__ == "__main__":
    raise SystemExit(main())
