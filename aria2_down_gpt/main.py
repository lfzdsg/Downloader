from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gui.app import Aria2DownloaderApp


def main() -> int:
    app = Aria2DownloaderApp(project_root=ROOT)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
