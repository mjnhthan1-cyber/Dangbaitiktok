"""Content package generator for deliverables 01..05, 08, 09, 10."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_content_pack(day_dir: Path, spec: dict[str, Any]) -> dict[str, str]:
    """Write structured text deliverables for both Mode A (NotebookLM) and Mode B (Phone Sim)."""
    day_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, str] = {}

    # 01_Noi_dung_chuyen_sau.txt
    p01 = day_dir / "01_Noi_dung_chuyen_sau.txt"
    p01.write_text(spec["deep_research"].strip() + "\n", encoding="utf-8")
    written["01_Noi_dung_chuyen_sau.txt"] = str(p01)

    # 02_Kich_ban_video.txt
    script_lines = [
        f"TIÊU ĐỀ: {spec['title']}",
        f"THỜI LƯỢNG MỤC TIÊU: {spec.get('target_duration', '38–48 giây')}",
        f"GIỌNG ĐỌC: Nữ tiếng Việt (nhanh gọn, tự nhiên)",
        "",
    ]
    for i, sc in enumerate(spec["scenes"], start=1):
        script_lines.append(f"[{i:02d} - {sc.get('beat', 'NỘI DUNG')}]")
        script_lines.append(sc["narration"].strip())
        if sc.get("footnote"):
            script_lines.append(f"  * Chú thích màn hình: {sc['footnote']}")
        script_lines.append("")
    p02 = day_dir / "02_Kich_ban_video.txt"
    p02.write_text("\n".join(script_lines).strip() + "\n", encoding="utf-8")
    written["02_Kich_ban_video.txt"] = str(p02)

    # 03_Storyboard.txt (Human-readable + machine-readable JSON block)
    sb_lines = [
        f"STORYBOARD VIDEO: {spec['title']}",
        f"NỀN TẢNG THIẾT BỊ: {spec.get('platform', 'android').upper()}",
        "=" * 60,
        "",
    ]
    for i, sc in enumerate(spec["scenes"], start=1):
        sb_lines.append(f"Cảnh {i:02d} | {sc.get('beat', '')} | Loại: {sc.get('type', 'settings')}")
        sb_lines.append(f"  - Lời thoại: {sc['narration']}")
        sb_lines.append(f"  - Hình ảnh: {sc.get('visual_note', '')}")
        if sc.get("sfx"):
            sb_lines.append(f"  - SFX: {sc['sfx']}")
        if sc.get("footnote"):
            sb_lines.append(f"  - Chú thích đáy màn hình: {sc['footnote']}")
        sb_lines.append("")
    sb_lines.append("--- STORYBOARD_JSON ---")
    sb_lines.append(json.dumps(spec["scenes"], ensure_ascii=False, indent=2))
    p03 = day_dir / "03_Storyboard.txt"
    p03.write_text("\n".join(sb_lines).strip() + "\n", encoding="utf-8")
    written["03_Storyboard.txt"] = str(p03)

    # 04_Prompt_hinh_anh.txt (For NotebookLM Explainer Custom Visual Style)
    p04 = day_dir / "04_Prompt_hinh_anh.txt"
    p04.write_text(spec["prompt_visual_style"].strip() + "\n", encoding="utf-8")
    written["04_Prompt_hinh_anh.txt"] = str(p04)

    # 05_Prompt_chu_de.txt (For NotebookLM Short 9:16 Vietnamese steering prompt)
    p05 = day_dir / "05_Prompt_chu_de.txt"
    p05.write_text(spec["prompt_topic"].strip() + "\n", encoding="utf-8")
    written["05_Prompt_chu_de.txt"] = str(p05)

    # 08_Caption.txt
    cap = spec["caption_pack"]
    hashtags = " ".join(
        h if h.startswith("#") else f"#{h}" for h in cap["hashtags"]
    )
    cap_lines = [
        f"TIÊU ĐỀ NGẮN:\n{cap['short_title']}",
        "",
        f"TIÊU ĐỀ ẢNH BÌA:\n{cap['cover_title']}",
        "",
        f"CAPTION ĐĂNG TIKTOK:\n{cap['caption']}",
        "",
        f"CÂU HỎI KÉO BÌNH LUẬN:\n{cap['comment_question']}",
        "",
        f"HASHTAG:\n{hashtags}",
        "",
        "KHAI BÁO NỀN TẢNG (BẮT BUỘC KIỂM TRA KHI ĐĂNG):",
        "- Nội dung do AI tạo (AI-generated content): BẬT công tắc khai báo AI trên TikTok.",
        f"- Nội dung thương mại / Quảng cáo: {cap.get('commercial_disclosure', 'Không (nội dung chia sẻ kiến thức thuần túy)')}.",
    ]
    p08 = day_dir / "08_Caption.txt"
    p08.write_text("\n".join(cap_lines).strip() + "\n", encoding="utf-8")
    written["08_Caption.txt"] = str(p08)

    # 09_Nguon_tham_khao.txt
    ref_lines = ["DANH SÁCH NGUỒN THAM KHẢO & KIỂM CHỨNG", "=" * 45, ""]
    for idx, ref in enumerate(spec["references"], start=1):
        ref_lines.append(f"{idx}. {ref}")
    p09 = day_dir / "09_Nguon_tham_khao.txt"
    p09.write_text("\n".join(ref_lines).strip() + "\n", encoding="utf-8")
    written["09_Nguon_tham_khao.txt"] = str(p09)

    # Save spec json inside _work for reproducible rerenders
    work_dir = day_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "spec.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return written


def write_report(day_dir: Path, report: dict[str, Any]) -> Path:
    """Write 10_Bao_cao.json."""
    p10 = day_dir / "10_Bao_cao.json"
    p10.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p10
