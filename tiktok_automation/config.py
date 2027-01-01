"""Configuration and path utilities for TikTok Automation."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
AUTOMATION_ROOT = REPO_ROOT / "TikTok_Automation"
CONFIG_PATH = AUTOMATION_ROOT / "config.json"
QUEUE_PATH = AUTOMATION_ROOT / "input" / "queue.json"
HISTORY_PATH = AUTOMATION_ROOT / "history" / "processed.json"
OUTPUT_ROOT = AUTOMATION_ROOT / "output"

VN_TZ = timezone(timedelta(hours=7))


def today_vn_str() -> str:
    """Return current date in Vietnam timezone (YYYY-MM-DD)."""
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load TikTok_Automation/config.json."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg: dict[str, Any], path: Path = CONFIG_PATH) -> None:
    """Persist TikTok_Automation/config.json."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def get_day_output_dir(date_str: str | None = None) -> Path:
    """Ensure and return TikTok_Automation/output/YYYY-MM-DD directory."""
    day = date_str or today_vn_str()
    out_dir = OUTPUT_ROOT / day
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def find_vietnamese_bold_font() -> str:
    """Locate a crisp Vietnamese-capable Bold TrueType font on Linux, Windows, or macOS."""
    import os

    candidates = [
        # Linux
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        # Windows (Segoe UI Bold / Arial Bold / Tahoma Bold support full Vietnamese diacritics)
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        # macOS
        "/Library/Fonts/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Tahoma Bold.ttf",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        candidates.insert(4, str(Path(local_app_data) / "Microsoft" / "Windows" / "Fonts" / "NotoSans-Bold.ttf"))

    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    try:
        res = subprocess.run(
            ["fc-match", "-f", "%{file}", "Noto Sans:style=Bold:lang=vi"],
            capture_output=True,
            text=True,
            check=False,
        )
        matched = res.stdout.strip()
        if matched and Path(matched).exists():
            return matched
    except FileNotFoundError:
        pass
    return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
