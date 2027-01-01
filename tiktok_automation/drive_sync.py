"""Google Drive bridge via official `gdrive` CLI with rate-limit retry."""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from .config import load_config, save_config


def extract_drive_file_id(url_or_id: str) -> str:
    """Extract a Google Drive file/folder ID from a URL or raw ID."""
    s = url_or_id.strip()
    for pattern in (
        r"/file/d/([A-Za-z0-9_-]{20,})",
        r"/folders/([A-Za-z0-9_-]{20,})",
        r"[?&]id=([A-Za-z0-9_-]{20,})",
        r"^([A-Za-z0-9_-]{20,})$",
    ):
        m = re.search(pattern, s)
        if m:
            return m.group(1)
    return ""


def _run_gdrive(args: list[str], retries: int = 4, backoff_sec: int = 18) -> str:
    """Run a gdrive CLI command with retry on transient 403 rateLimitExceeded."""
    last_err = ""
    for attempt in range(1, retries + 1):
        res = subprocess.run(
            ["gdrive", *args],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return res.stdout.strip()
        combined = f"{res.stderr}\n{res.stdout}"
        last_err = combined.strip()
        if "rateLimitExceeded" in combined or "RATE_LIMIT_EXCEEDED" in combined or "429" in combined:
            if attempt < retries:
                time.sleep(backoff_sec * attempt)
                continue
        raise RuntimeError(f"gdrive {' '.join(args)} failed: {last_err}")
    raise RuntimeError(f"gdrive {' '.join(args)} failed after {retries} retries: {last_err}")


def download_drive_file(file_id_or_url: str, out_path: Path) -> Path:
    """Download a file from Google Drive to `out_path`."""
    fid = extract_drive_file_id(file_id_or_url)
    if not fid:
        raise ValueError(f"Invalid Google Drive URL/ID: {file_id_or_url}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    _run_gdrive(["readonly", "download", fid, "--out", str(out_path)])
    return out_path


def _parse_id_from_output(output: str) -> str:
    """Extract created/found Drive item ID from JSON or text CLI output."""
    text = output.strip()
    if text.startswith("{") or text.startswith("["):
        data = json.loads(text)
        if isinstance(data, dict):
            if "id" in data:
                return str(data["id"])
            for key in ("files", "items", "results"):
                if isinstance(data.get(key), list) and data[key]:
                    return str(data[key][0]["id"])
        elif isinstance(data, list) and data:
            return str(data[0]["id"])
    m_explicit = re.search(r"(?:\bID:\s*|/d/|/folders/)([A-Za-z0-9_-]{20,})", text)
    if m_explicit:
        return m_explicit.group(1)
    m = re.search(r"\b([A-Za-z0-9_-]{28,})\b", text)
    return m.group(1) if m else ""


def ensure_drive_folder(name: str, parent_id: str | None = None) -> str:
    """Find or create a folder by exact name on Google Drive."""
    search_args = ["readonly", "search", "--name-exact", name, "--type", "folder", "--json"]
    if parent_id:
        search_args.extend(["--parent-id", parent_id])
    out = _run_gdrive(search_args)
    fid = _parse_id_from_output(out)
    if fid:
        return fid

    mkdir_args = ["mutate", "mkdir", name, "--json"]
    if parent_id:
        mkdir_args.extend(["--parent", parent_id])
    created = _run_gdrive(mkdir_args)
    fid = _parse_id_from_output(created)
    if not fid:
        raise RuntimeError(f"Could not parse folder ID from gdrive mkdir output: {created}")
    return fid


def ensure_project_day_folder(date_str: str) -> tuple[str, str]:
    """Ensure TikTok_Automation/<YYYY-MM-DD> exists on Drive and return (folder_id, url)."""
    cfg = load_config()
    gd_cfg = cfg.setdefault("google_drive", {})
    root_name = gd_cfg.get("root_folder_name", "TikTok_Automation")
    root_id = gd_cfg.get("root_folder_id", "")
    if not root_id:
        root_id = ensure_drive_folder(root_name)
        gd_cfg["root_folder_id"] = root_id
        save_config(cfg)
    day_id = ensure_drive_folder(date_str, parent_id=root_id)
    return day_id, f"https://drive.google.com/drive/folders/{day_id}"


def upload_or_update_file(local_path: Path, parent_folder_id: str) -> dict[str, str]:
    """Upload a local file to Drive folder (updating in place if same filename already exists)."""
    if not local_path.exists():
        raise FileNotFoundError(local_path)
    out = _run_gdrive(
        [
            "readonly",
            "search",
            "--name-exact",
            local_path.name,
            "--parent-id",
            parent_folder_id,
            "--json",
        ]
    )
    existing_id = _parse_id_from_output(out)
    if existing_id:
        _run_gdrive(["mutate", "update", existing_id, str(local_path)])
        fid = existing_id
    else:
        res = _run_gdrive(["mutate", "upload", str(local_path), "--parent", parent_folder_id, "--json"])
        fid = _parse_id_from_output(res)
    return {
        "name": local_path.name,
        "file_id": fid,
        "url": f"https://drive.google.com/file/d/{fid}/view" if fid else "",
    }


def ensure_drive_input_folder() -> tuple[str, str]:
    """Ensure TikTok_Automation/input dropbox folder exists on Drive and cache its ID in config.json."""
    cfg = load_config()
    gd_cfg = cfg.setdefault("google_drive", {})
    root_name = gd_cfg.get("root_folder_name", "TikTok_Automation")
    root_id = gd_cfg.get("root_folder_id", "")
    if not root_id:
        root_id = ensure_drive_folder(root_name)
        gd_cfg["root_folder_id"] = root_id
        save_config(cfg)

    input_id = gd_cfg.get("input_folder_id", "")
    if not input_id:
        input_id = ensure_drive_folder("input", parent_id=root_id)
        gd_cfg["input_folder_id"] = input_id
        save_config(cfg)
    return input_id, f"https://drive.google.com/drive/folders/{input_id}"


def list_drive_input_videos(max_items: int = 20) -> dict[str, Any]:
    """List video files inside TikTok_Automation/input sorted newest-first."""
    folder_id, folder_url = ensure_drive_input_folder()
    out = _run_gdrive(["readonly", "ls", folder_id, "--max", str(max_items), "--json"])
    raw = json.loads(out) if out.strip().startswith(("{", "[")) else []
    items = raw.get("files", raw.get("items", [])) if isinstance(raw, dict) else raw
    video_exts = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
    videos = []
    for it in items:
        if not isinstance(it, dict):
            continue
        name = str(it.get("name", ""))
        mime = str(it.get("mimeType", ""))
        if name.lower().endswith(video_exts) or mime.startswith("video/"):
            videos.append(
                {
                    "id": str(it.get("id", "")),
                    "name": name,
                    "modifiedTime": str(it.get("modifiedTime", "")),
                    "url": f"https://drive.google.com/file/d/{it.get('id', '')}/view",
                }
            )
    videos.sort(key=lambda x: x.get("modifiedTime", ""), reverse=True)
    return {
        "folder_id": folder_id,
        "folder_url": folder_url,
        "count": len(videos),
        "videos": videos,
    }


def pull_latest_drive_input_video(out_path: Path) -> dict[str, Any]:
    """Download the most recently uploaded sample video from TikTok_Automation/input."""
    listing = list_drive_input_videos()
    videos = listing.get("videos", [])
    if not videos:
        raise FileNotFoundError(
            f"Thư mục TikTok_Automation/input ({listing['folder_url']}) chưa có file video mẫu nào."
        )
    latest = videos[0]
    download_drive_file(latest["id"], out_path)
    return {
        "folder_url": listing["folder_url"],
        "downloaded": str(out_path),
        "file": latest,
    }


def upload_day_deliverables(day_dir: Path, date_str: str, include_notebooklm_sources: bool = True) -> dict[str, Any]:
    """Upload final video, thumbnail, caption, and optionally NotebookLM source docs to Google Drive."""
    folder_id, folder_url = ensure_project_day_folder(date_str)
    uploaded: dict[str, dict[str, str]] = {}

    targets = ["07_Video_TikTok.mp4", "thumbnail.jpg", "08_Caption.txt"]
    if include_notebooklm_sources:
        targets = [
            "01_Noi_dung_chuyen_sau.txt",
            "02_Kich_ban_video.txt",
            "03_Storyboard.txt",
            "05_Prompt_chu_de.txt",
            *targets,
        ]

    for filename in targets:
        p = day_dir / filename
        if p.exists():
            uploaded[filename] = upload_or_update_file(p, folder_id)

    return {
        "folder_id": folder_id,
        "folder_url": folder_url,
        "files": uploaded,
    }
