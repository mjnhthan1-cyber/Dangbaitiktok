"""Multi-source intake (YouTube, TikTok, Google Drive video, or direct topic/transcript)."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import requests

from .drive_sync import download_drive_file, extract_drive_file_id


def detect_source_type(source: str) -> str:
    s = source.strip()
    if re.search(r"(youtube\.com|youtu\.be)", s, re.I):
        return "youtube"
    if re.search(r"tiktok\.com", s, re.I):
        return "tiktok"
    if re.search(r"drive\.google\.com", s, re.I):
        return "gdrive"
    if Path(s).exists():
        return "local_file"
    return "topic"


def _parse_vtt_to_text(vtt_path: Path) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    for raw in vtt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if (
            not line
            or line.startswith("WEBVTT")
            or line.startswith("Kind:")
            or line.startswith("Language:")
            or "-->" in line
            or line.isdigit()
        ):
            continue
        clean = re.sub(r"<[^>]+>", "", line).strip()
        if clean and clean not in seen:
            seen.add(clean)
            lines.append(clean)
    return " ".join(lines)


def transcribe_media_whisper(media_path: Path, model_name: str = "small") -> dict[str, Any]:
    """Transcribe local audio/video with faster-whisper and return text + word timestamps."""
    from faster_whisper import WhisperModel
    from .postprod import decode_audio_ffmpeg_16k

    audio_arr = decode_audio_ffmpeg_16k(media_path)
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        audio_arr,
        language="vi",
        word_timestamps=True,
        vad_filter=True,
    )
    words: list[dict[str, Any]] = []
    text_parts: list[str] = []
    for seg in segments:
        text_parts.append(seg.text.strip())
        if seg.words:
            for w in seg.words:
                token = w.word.strip()
                if token:
                    words.append(
                        {
                            "word": token,
                            "start": round(float(w.start), 3),
                            "end": round(float(w.end), 3),
                        }
                    )
    return {
        "language": info.language,
        "duration": round(float(info.duration), 2),
        "text": " ".join(text_parts).strip(),
        "words": words,
    }


def inspect_youtube(url: str) -> dict[str, Any]:
    """Fetch public YouTube metadata and subtitles via yt-dlp without bypassing restrictions."""
    res = subprocess.run(
        ["yt-dlp", "--skip-download", "--dump-json", "--no-warnings", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return {
            "source_type": "youtube",
            "url": url,
            "accessible": False,
            "error": res.stderr.strip() or res.stdout.strip(),
            "message": "Không thể truy cập link YouTube này tự động. Vui lòng cung cấp transcript hoặc video có quyền sử dụng.",
        }
    meta = json.loads(res.stdout)
    transcript = ""
    with tempfile.TemporaryDirectory() as tmp:
        sub_res = subprocess.run(
            [
                "yt-dlp",
                "--skip-download",
                "--write-auto-subs",
                "--write-subs",
                "--sub-langs",
                "vi.*,vi,en.*",
                "--sub-format",
                "vtt",
                "-o",
                str(Path(tmp) / "sub.%(ext)s"),
                "--no-warnings",
                url,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if sub_res.returncode == 0:
            vtts = sorted(Path(tmp).glob("*.vtt"))
            if vtts:
                vi_vtts = [p for p in vtts if ".vi" in p.name]
                transcript = _parse_vtt_to_text(vi_vtts[0] if vi_vtts else vtts[0])

    return {
        "source_type": "youtube",
        "url": url,
        "accessible": True,
        "title": meta.get("title", ""),
        "channel": meta.get("uploader") or meta.get("channel", ""),
        "duration": meta.get("duration"),
        "description": meta.get("description", ""),
        "transcript": transcript,
    }


def inspect_tiktok(url: str) -> dict[str, Any]:
    """Attempt permitted metadata fetch via TikTok oEmbed and yt-dlp; report clearly if blocked."""
    oembed_data: dict[str, Any] = {}
    try:
        r = requests.get(
            "https://www.tiktok.com/oembed",
            params={"url": url},
            timeout=10,
        )
        if r.ok:
            oembed_data = r.json()
    except requests.RequestException:
        pass

    res = subprocess.run(
        ["yt-dlp", "--skip-download", "--dump-json", "--no-warnings", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        meta = json.loads(res.stdout)
        return {
            "source_type": "tiktok",
            "url": url,
            "accessible": True,
            "title": meta.get("title") or oembed_data.get("title", ""),
            "channel": meta.get("uploader") or oembed_data.get("author_name", ""),
            "duration": meta.get("duration"),
            "description": meta.get("description", ""),
            "transcript": "",
            "note": "TikTok thường không có phụ đề rời; nếu cần lời thoại chính xác hãy tải video lên Google Drive hoặc gửi transcript.",
        }

    return {
        "source_type": "tiktok",
        "url": url,
        "accessible": False,
        "oembed_title": oembed_data.get("title", ""),
        "error": (res.stderr.strip() or res.stdout.strip())[:400],
        "message": (
            "Không thể truy cập trực tiếp nội dung video TikTok này từ máy chủ Cloud "
            "(có thể bị giới hạn khu vực hoặc yêu cầu đăng nhập). "
            "Vui lòng tải video mẫu lên Google Drive hoặc gửi transcript."
        ),
    }


def inspect_source(source: str, work_dir: Path | None = None, whisper_model: str = "small") -> dict[str, Any]:
    """Unified source intake router."""
    stype = detect_source_type(source)
    if stype == "youtube":
        return inspect_youtube(source)
    if stype == "tiktok":
        return inspect_tiktok(source)
    if stype == "gdrive":
        file_id = extract_drive_file_id(source)
        if not file_id:
            return {"source_type": "gdrive", "accessible": False, "message": "Link Google Drive không hợp lệ."}
        target_dir = work_dir or Path(tempfile.mkdtemp(prefix="tiktok_ingest_"))
        target_dir.mkdir(parents=True, exist_ok=True)
        local_video = target_dir / "source_drive.mp4"
        download_drive_file(file_id, local_video)
        stt = transcribe_media_whisper(local_video, model_name=whisper_model)
        return {
            "source_type": "gdrive",
            "url": source,
            "accessible": True,
            "local_path": str(local_video),
            "duration": stt["duration"],
            "transcript": stt["text"],
            "words": stt["words"],
        }
    if stype == "local_file":
        p = Path(source)
        if p.suffix.lower() in {".mp4", ".mov", ".mkv", ".mp3", ".wav", ".m4a"}:
            stt = transcribe_media_whisper(p, model_name=whisper_model)
            return {
                "source_type": "local_media",
                "local_path": str(p),
                "accessible": True,
                "duration": stt["duration"],
                "transcript": stt["text"],
                "words": stt["words"],
            }
        return {
            "source_type": "local_text",
            "local_path": str(p),
            "accessible": True,
            "transcript": p.read_text(encoding="utf-8"),
        }
    return {
        "source_type": "topic",
        "accessible": True,
        "topic": source.strip(),
        "transcript": "",
    }
