"""兼容入口：python run.py [serve|seed|evaluate]，等价于 `inquiry-radar`。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from inquiry_radar.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
