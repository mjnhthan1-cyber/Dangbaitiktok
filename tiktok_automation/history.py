"""History deduplication, daily quota enforcement, and queue management."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import HISTORY_PATH, QUEUE_PATH, VN_TZ, load_config, today_vn_str


def normalize_source_key(source: str) -> str:
    """Normalize a URL or topic string into a canonical deduplication key."""
    s = source.strip()
    if s.startswith(("http://", "https://")):
        # Strip tracking query params on TikTok/YouTube while preserving video ID
        m_tt = re.search(r"tiktok\.com/@[^/]+/video/(\d+)", s)
        if m_tt:
            return f"tiktok:{m_tt.group(1)}"
        m_yt = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", s)
        if m_yt:
            return f"youtube:{m_yt.group(1)}"
        m_gd = re.search(r"(?:/d/|id=)([A-Za-z0-9_-]{20,})", s)
        if m_gd:
            return f"gdrive:{m_gd.group(1)}"
        return s.split("?")[0].rstrip("/").lower()
    slug = re.sub(r"\s+", " ", s.lower())
    return "topic:" + hashlib.sha1(slug.encode("utf-8")).hexdigest()[:12]


def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_history(path: Path = HISTORY_PATH) -> dict[str, Any]:
    return _read_json(path, {"records": []})


def save_history(data: dict[str, Any], path: Path = HISTORY_PATH) -> None:
    _write_json(path, data)


def load_queue(path: Path = QUEUE_PATH) -> dict[str, Any]:
    return _read_json(path, {"queue": []})


def save_queue(data: dict[str, Any], path: Path = QUEUE_PATH) -> None:
    _write_json(path, data)


def is_duplicate(source: str, history_path: Path = HISTORY_PATH) -> dict[str, Any] | None:
    """Return existing record if source was already processed."""
    key = normalize_source_key(source)
    hist = load_history(history_path)
    for rec in hist.get("records", []):
        if rec.get("source_key") == key:
            return rec
    return None


def count_produced_on_date(
    date_str: str | None = None, history_path: Path = HISTORY_PATH
) -> int:
    """Count completed/ready/published videos produced on the target date."""
    day = date_str or today_vn_str()
    hist = load_history(history_path)
    active_statuses = {"ready_for_manual_upload", "published", "completed"}
    return sum(
        1
        for rec in hist.get("records", [])
        if rec.get("date") == day and rec.get("status") in active_statuses
    )


def can_produce_today(
    date_str: str | None = None,
    history_path: Path = HISTORY_PATH,
    max_per_day: int | None = None,
) -> bool:
    limit = max_per_day if max_per_day is not None else load_config()["channel"]["max_videos_per_day"]
    return count_produced_on_date(date_str, history_path) < limit


def enqueue_item(
    source: str,
    note: str = "",
    queue_path: Path = QUEUE_PATH,
) -> dict[str, Any]:
    """Add an overflow source to input/queue.json if not already queued."""
    key = normalize_source_key(source)
    q = load_queue(queue_path)
    for item in q["queue"]:
        if item.get("source_key") == key:
            return item
    entry = {
        "source": source,
        "source_key": key,
        "note": note,
        "queued_at": datetime.now(VN_TZ).isoformat(),
        "status": "queued",
    }
    q["queue"].append(entry)
    save_queue(q, queue_path)
    return entry


def pop_next_queued(queue_path: Path = QUEUE_PATH) -> dict[str, Any] | None:
    """Pop the oldest queued item, if any."""
    q = load_queue(queue_path)
    if not q["queue"]:
        return None
    item = q["queue"].pop(0)
    save_queue(q, queue_path)
    return item


def upsert_record(
    source: str,
    title: str,
    date_str: str,
    mode: str,
    status: str,
    output_dir: str,
    drive_video_url: str = "",
    tiktok_url: str = "",
    history_path: Path = HISTORY_PATH,
) -> dict[str, Any]:
    """Insert or update a production record in history/processed.json."""
    key = normalize_source_key(source)
    hist = load_history(history_path)
    now_iso = datetime.now(VN_TZ).isoformat()
    for rec in hist["records"]:
        if rec.get("source_key") == key and rec.get("date") == date_str:
            rec.update(
                {
                    "title": title,
                    "mode": mode,
                    "status": status,
                    "output_dir": output_dir,
                    "drive_video_url": drive_video_url or rec.get("drive_video_url", ""),
                    "tiktok_url": tiktok_url or rec.get("tiktok_url", ""),
                    "updated_at": now_iso,
                }
            )
            save_history(hist, history_path)
            return rec

    rec = {
        "source": source,
        "source_key": key,
        "title": title,
        "date": date_str,
        "mode": mode,
        "status": status,
        "output_dir": output_dir,
        "drive_video_url": drive_video_url,
        "tiktok_url": tiktok_url,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    hist["records"].append(rec)
    save_history(hist, history_path)
    return rec
