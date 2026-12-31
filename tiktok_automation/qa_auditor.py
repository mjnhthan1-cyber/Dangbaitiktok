"""Closed-loop AI QA Auditor helpers: frame-to-voice extraction, audit manifest, and persistent lessons ledger."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from .config import AUTOMATION_ROOT, VN_TZ
from .postprod import decode_audio_ffmpeg_16k, probe_video

QA_LESSONS_JSON = AUTOMATION_ROOT / "qa_lessons.json"
QA_LESSONS_MD = AUTOMATION_ROOT / "qa_lessons.md"


def load_qa_lessons() -> dict[str, Any]:
    """Load persistent QA failure lessons and active preventive rules."""
    if not QA_LESSONS_JSON.exists():
        return {"lessons": [], "active_rules": []}
    data = json.loads(QA_LESSONS_JSON.read_text(encoding="utf-8"))
    data.setdefault("lessons", [])
    data.setdefault("active_rules", [])
    return data


def _render_lessons_markdown(data: dict[str, Any]) -> str:
    lines = [
        "# SỔ KINH NGHIỆM KIỂM DUYỆT VIDEO (AI QA AUDITOR LESSONS)",
        "",
        "> Tự động cập nhật mỗi khi AI Agent Kiểm Duyệt (`video-qa-auditor`) phát hiện lỗi. "
        "Mọi video mới BẮT BUỘC đọc các quy tắc phòng ngừa dưới đây trước khi viết kịch bản và dựng hình.",
        "",
        "## Quy tắc phòng ngừa đang áp dụng (BẮT BUỘC)",
        "",
    ]
    rules = data.get("active_rules", [])
    if not rules:
        lines.append("- *(Chưa có quy tắc nào được ghi nhận)*")
    else:
        for i, r in enumerate(rules, 1):
            lines.append(f"{i}. {r}")

    lines.extend(["", "## Lịch sử lỗi & Thay đổi đã thực hiện", ""])
    for item in data.get("lessons", []):
        lines.extend(
            [
                f"### [{item['lesson_id']}] Ngày video: `{item['video_date']}` (Lần {item['attempt']} — `{item['engine']}`)",
                f"- **Trạng thái:** `{item['verdict']}`",
                f"- **Nguyên nhân gốc:** {item.get('root_cause', '')}",
                f"- **Thay đổi đã áp dụng để làm lại:** {item.get('action_taken', '')}",
                f"- **Kinh nghiệm rút ra (Quy tắc cho lần sau):** {item.get('preventive_rule', '')}",
            ]
        )
        defects = item.get("defects", [])
        if defects:
            lines.append("- **Các mốc lỗi chi tiết:**")
            for d in defects:
                lines.append(
                    f"  - `{d.get('time', '?')}` | Voice: *{d.get('voice', '')}* | "
                    f"Màn hình thực tế: *{d.get('screen', '')}* | Lỗi: {d.get('issue', '')}"
                )
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def save_qa_lessons(data: dict[str, Any]) -> None:
    QA_LESSONS_JSON.parent.mkdir(parents=True, exist_ok=True)
    QA_LESSONS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    QA_LESSONS_MD.write_text(_render_lessons_markdown(data), encoding="utf-8")


def record_qa_result(
    day_dir: Path,
    video_date: str,
    engine: str,
    attempt: int,
    verdict: str,
    checks: list[dict[str, Any]],
    root_cause: str = "",
    action_taken: str = "",
    preventive_rule: str = "",
) -> dict[str, Any]:
    """Record a QA attempt in 11_QA_Report.json and append lessons to qa_lessons.json on FAIL."""
    verdict_norm = verdict.strip().upper()
    if verdict_norm not in {"PASS", "FAIL"}:
        raise ValueError(f"Verdict must be PASS or FAIL, got: {verdict}")

    report_path = day_dir / "11_QA_Report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        report = {"video_date": video_date, "attempts": [], "final_verdict": "PENDING"}

    defects = [c for c in checks if str(c.get("status", "")).upper() == "FAIL"]
    attempt_entry = {
        "attempt": attempt,
        "timestamp": datetime.now(VN_TZ).isoformat(),
        "engine": engine,
        "verdict": verdict_norm,
        "total_checks": len(checks),
        "failed_count": len(defects),
        "checks": checks,
        "root_cause": root_cause,
        "action_taken": action_taken,
        "preventive_rule": preventive_rule,
    }
    report["attempts"].append(attempt_entry)
    report["final_verdict"] = verdict_norm
    report["updated_at"] = datetime.now(VN_TZ).isoformat()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lesson_saved = None
    if verdict_norm == "FAIL" or preventive_rule.strip():
        lessons_data = load_qa_lessons()
        next_num = len(lessons_data["lessons"]) + 1
        lesson_id = f"L{next_num:03d}"
        lesson = {
            "lesson_id": lesson_id,
            "recorded_at": datetime.now(VN_TZ).isoformat(),
            "video_date": video_date,
            "attempt": attempt,
            "engine": engine,
            "verdict": verdict_norm,
            "defects": defects,
            "root_cause": root_cause.strip(),
            "action_taken": action_taken.strip(),
            "preventive_rule": preventive_rule.strip(),
        }
        lessons_data["lessons"].append(lesson)
        if preventive_rule.strip() and preventive_rule.strip() not in lessons_data["active_rules"]:
            lessons_data["active_rules"].append(preventive_rule.strip())
        save_qa_lessons(lessons_data)
        lesson_saved = lesson

    return {
        "report_path": str(report_path),
        "verdict": verdict_norm,
        "failed_count": len(defects),
        "lesson_saved": lesson_saved,
        "lessons_md": str(QA_LESSONS_MD),
    }


def _extract_frame(video_path: Path, ts: float, out_path: Path, width: int = 360, height: int = 640) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{max(0.0, ts):.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-vf",
            f"scale={width}:{height}:force_original_aspect_ratio=decrease",
            "-q:v",
            "3",
            str(out_path),
        ],
        capture_output=True,
        check=True,
    )
    return out_path


def _build_contact_sheet(
    frame_entries: list[dict[str, Any]],
    out_path: Path,
    cols: int = 4,
    tile_w: int = 324,
    tile_h: int = 576,
) -> Path:
    if not frame_entries:
        raise ValueError("No frames to build contact sheet")
    rows = (len(frame_entries) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile_w, rows * tile_h), (12, 14, 18))
    for i, entry in enumerate(frame_entries):
        im = Image.open(entry["frame_path"]).convert("RGB").resize((tile_w, tile_h))
        draw = ImageDraw.Draw(im)
        label = f"#{entry['idx']} | {entry['ts']:.1f}s"
        draw.rectangle([0, 0, 155, 32], fill=(0, 0, 0))
        draw.text((8, 7), label, fill=(255, 230, 0))
        sheet.paste(im, ((i % cols) * tile_w, (i // cols) * tile_h))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=88)
    return out_path


def prepare_qa_audit_bundle(
    video_path: Path,
    day_dir: Path,
    attempt: int = 1,
    whisper_model: str = "base",
) -> dict[str, Any]:
    """Transcribe video audio with faster-whisper and extract synced frames + contact sheet for AI QA Auditor."""
    from faster_whisper import WhisperModel

    meta = probe_video(video_path)
    duration = float(meta["duration"])
    audit_dir = day_dir / "_work" / "qa_audit" / f"attempt_{attempt}"
    audit_dir.mkdir(parents=True, exist_ok=True)

    audio = decode_audio_ffmpeg_16k(video_path)
    model = WhisperModel(whisper_model, device="cpu", compute_type="int8")
    raw_segments, _ = model.transcribe(audio, language="vi", word_timestamps=False)

    segments: list[dict[str, Any]] = []
    frame_entries: list[dict[str, Any]] = []
    frame_idx = 0

    for seg in raw_segments:
        text = seg.text.strip()
        if not text:
            continue
        start = round(float(seg.start), 2)
        end = round(min(duration, float(seg.end)), 2)
        span = end - start
        # Split long segments (>4.2s) into 2 sample points so mid-segment UI taps are never missed
        if span > 4.2:
            sample_times = [round(start + span * 0.28, 2), round(start + span * 0.75, 2)]
        else:
            sample_times = [round((start + end) / 2.0, 2)]

        seg_frames = []
        for ts in sample_times:
            frame_idx += 1
            ts_clamped = min(max(0.1, ts), max(0.1, duration - 0.15))
            fp = audit_dir / f"frame_{frame_idx:02d}_{ts_clamped:.2f}s.jpg"
            _extract_frame(video_path, ts_clamped, fp)
            entry = {
                "idx": frame_idx,
                "ts": ts_clamped,
                "seg_start": start,
                "seg_end": end,
                "voice": text,
                "frame_path": str(fp),
            }
            frame_entries.append(entry)
            seg_frames.append(entry)

        segments.append(
            {
                "start": start,
                "end": end,
                "voice": text,
                "frames": seg_frames,
            }
        )

    sheet_path = _build_contact_sheet(frame_entries, audit_dir / "contact_sheet.jpg")
    lessons = load_qa_lessons()

    manifest = {
        "video_path": str(video_path),
        "attempt": attempt,
        "video_meta": meta,
        "contact_sheet": str(sheet_path),
        "segments": segments,
        "frames": frame_entries,
        "active_preventive_rules": lessons.get("active_rules", []),
    }
    manifest_path = audit_dir / "audit_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "manifest_path": str(manifest_path),
        "contact_sheet": str(sheet_path),
        "frame_count": len(frame_entries),
        "segment_count": len(segments),
        "active_preventive_rules_count": len(lessons.get("active_rules", [])),
    }
