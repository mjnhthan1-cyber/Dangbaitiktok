"""Unit tests for TikTok Automation core logic (history, queue, alignment, pill rendering)."""

from __future__ import annotations

from pathlib import Path

from tiktok_automation.config import find_vietnamese_bold_font, load_config
from tiktok_automation.content_pack import write_content_pack
from tiktok_automation.drive_sync import extract_drive_file_id
from tiktok_automation.history import (
    can_produce_today,
    enqueue_item,
    is_duplicate,
    normalize_source_key,
    pop_next_queued,
    upsert_record,
)
from tiktok_automation.postprod import (
    align_words_to_reference_script,
    chunk_words_for_pills,
    render_pill_png,
)
from tiktok_automation.tts_sfx import generate_sfx, probe_duration


def test_source_key_normalization():
    k1 = normalize_source_key("https://www.tiktok.com/@tombietne/video/7723292089735269652?_r=1")
    k2 = normalize_source_key("https://www.tiktok.com/@tombietne/video/7723292089735269652")
    assert k1 == k2 == "tiktok:7723292089735269652"

    y1 = normalize_source_key("https://youtu.be/dQw4w9WgXcQ?si=abc")
    y2 = normalize_source_key("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=5s")
    assert y1 == y2 == "youtube:dQw4w9WgXcQ"


def test_drive_id_extraction():
    assert extract_drive_file_id("https://drive.google.com/open?id=1XcEBZB865y5V_md_gJsgRXseplANkMqL&usp=drive_fs") == "1XcEBZB865y5V_md_gJsgRXseplANkMqL"
    assert extract_drive_file_id("https://drive.google.com/file/d/1XcEBZB865y5V_md_gJsgRXseplANkMqL/view") == "1XcEBZB865y5V_md_gJsgRXseplANkMqL"


def test_history_daily_quota_and_queue(tmp_path: Path):
    hist = tmp_path / "processed.json"
    queue = tmp_path / "queue.json"
    assert can_produce_today("2026-12-30", history_path=hist, max_per_day=1)

    upsert_record(
        source="https://youtu.be/dQw4w9WgXcQ",
        title="Test tip",
        date_str="2026-12-30",
        mode="mode_b_phone_sim",
        status="ready_for_manual_upload",
        output_dir=str(tmp_path),
        history_path=hist,
    )
    assert is_duplicate("https://www.youtube.com/watch?v=dQw4w9WgXcQ", history_path=hist) is not None
    assert not can_produce_today("2026-12-30", history_path=hist, max_per_day=1)
    assert can_produce_today("2026-12-31", history_path=hist, max_per_day=1)

    enqueue_item("Mẹo tiết kiệm pin iPhone", queue_path=queue)
    enqueue_item("Mẹo tiết kiệm pin iPhone", queue_path=queue)  # dedup in queue
    item = pop_next_queued(queue_path=queue)
    assert item is not None and item["source"] == "Mẹo tiết kiệm pin iPhone"
    assert pop_next_queued(queue_path=queue) is None


def test_alignment_chunking_and_pill_png(tmp_path: Path):
    whisper_words = [
        {"word": "vào", "start": 0.0, "end": 0.25},
        {"word": "cài", "start": 0.25, "end": 0.45},
        {"word": "đặt", "start": 0.45, "end": 0.70},
        {"word": "bật", "start": 0.75, "end": 0.95},
        {"word": "khóa", "start": 0.95, "end": 1.25},
        {"word": "mạng", "start": 1.25, "end": 1.55},
    ]
    ref = "Vào Cài đặt, bật Khóa mạng."
    aligned = align_words_to_reference_script(whisper_words, ref)
    assert [w["word"] for w in aligned] == ["Vào", "Cài", "đặt,", "bật", "Khóa", "mạng."]

    chunks = chunk_words_for_pills(aligned, min_words=2, max_words=4)
    assert len(chunks) >= 2
    assert all(1 <= len(c["tokens"]) <= 4 for c in chunks)

    png_out = tmp_path / "pill.png"
    cfg = load_config()["subtitles"]
    render_pill_png(chunks[0]["tokens"], chunks[0]["highlight_indices"], png_out, find_vietnamese_bold_font(), cfg)
    assert png_out.exists() and png_out.stat().st_size > 500


def test_sfx_and_content_pack(tmp_path: Path):
    wav = generate_sfx("toggle", tmp_path / "toggle.wav")
    assert probe_duration(wav) > 0.05

    spec = {
        "title": "Chống trộm Android",
        "platform": "android",
        "deep_research": "Nội dung kiểm chứng.",
        "scenes": [
            {"beat": "HOOK", "type": "quick_settings", "narration": "Ai đó giật điện thoại.", "sfx": "alert"}
        ],
        "prompt_visual_style": "Phong cách hiện đại.",
        "prompt_topic": "Tập trung chống trộm Android.",
        "caption_pack": {
            "short_title": "Chặn trộm tắt mạng Android",
            "cover_title": "BẬT NGAY TRƯỚC KHI MẤT MÁY",
            "caption": "2 cài đặt cực quan trọng.",
            "comment_question": "Máy bạn bật chưa?",
            "hashtags": ["meoandroid", "baomat", "samsung"],
        },
        "references": ["https://support.google.com/android"],
    }
    written = write_content_pack(tmp_path / "2026-12-30", spec)
    for required in (
        "01_Noi_dung_chuyen_sau.txt",
        "02_Kich_ban_video.txt",
        "03_Storyboard.txt",
        "04_Prompt_hinh_anh.txt",
        "05_Prompt_chu_de.txt",
        "08_Caption.txt",
        "09_Nguon_tham_khao.txt",
    ):
        assert Path(written[required]).exists()


def test_notebooklm_arg_builder_and_id_extraction(tmp_path: Path):
    from tiktok_automation.notebooklm_runner import _extract_nested_id, build_generate_video_args

    p05 = tmp_path / "05_Prompt_chu_de.txt"
    p04 = tmp_path / "04_Prompt_hinh_anh.txt"
    p05.write_text("Tập trung hook nhanh", encoding="utf-8")
    p04.write_text("Phong cách tối giản công nghệ", encoding="utf-8")

    # Short format must NOT include --style or --style-prompt
    short_args = build_generate_video_args(
        notebook_id="nb-123",
        prompt_topic_path=p05,
        video_format="short",
        language="vi",
        style_prompt_path=p04,
        source_ids=["src-1", "src-2"],
    )
    assert "--format" in short_args and "short" in short_args
    assert "--style" not in short_args
    assert "--style-prompt" not in short_args
    assert short_args.count("-s") == 2

    # Explainer format includes --style custom --style-prompt
    exp_args = build_generate_video_args(
        notebook_id="nb-123",
        prompt_topic_path=p05,
        video_format="explainer",
        language="vi",
        style_prompt_path=p04,
    )
    assert "--style" in exp_args and "custom" in exp_args
    assert "--style-prompt" in exp_args

    assert _extract_nested_id({"notebook": {"id": "uuid-abc"}}, ("notebook", "id")) == "uuid-abc"
    assert _extract_nested_id({"task_id": "task-999"}, ("task_id", "artifact_id")) == "task-999"


def test_config_rules_and_outro_trim(tmp_path: Path):
    import subprocess
    from tiktok_automation.postprod import detect_and_trim_notebooklm_outro, probe_video

    cfg = load_config()
    assert cfg["channel"]["name"] == "Bấm Bừa Mà Hay"
    assert cfg["channel"]["tiktok_id"] == "@bambuamahay"
    assert "FPT Shop" not in cfg["channel"]["persona"]
    assert cfg["remix_rules"]["preserve_os_strict"] is True
    assert cfg["routing"]["default_mode"] == "mode_a_notebooklm"
    assert cfg["routing"]["phone_or_app_tips"] == "mode_a_notebooklm"
    assert cfg["routing"]["news_comparison_advice_home_appliances"] == "mode_a_notebooklm"
    assert cfg["notebooklm"]["auto_trim_outro"] is True

    # Synthesize a 10s test clip: 7.5s dark content + 2.5s pure-white outro splash
    sample = tmp_path / "with_outro.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=#111318:s=360x640:d=7.5:r=24",
            "-f", "lavfi", "-i", "color=c=white:s=360x640:d=2.5:r=24",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map", "[v]", "-map", "2:a",
            "-t", "10", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(sample),
        ],
        capture_output=True,
        check=True,
    )
    trimmed = tmp_path / "trimmed.mp4"
    res = detect_and_trim_notebooklm_outro(sample, trimmed, tmp_path / "work")
    assert res["outro_trimmed"] is True
    assert 6.5 <= probe_video(trimmed)["duration"] <= 7.8


def test_master_token_bootstrap(tmp_path: Path, monkeypatch):
    from tiktok_automation.notebooklm_runner import _prepare_nlm_env

    monkeypatch.setenv("NOTEBOOKLM_HOME", str(tmp_path / "nlm_home"))
    monkeypatch.setenv("NOTEBOOKLM_MASTER_TOKEN_JSON", '{"token":"dummy"}')
    monkeypatch.setenv("NOTEBOOKLM_AUTH_JSON", '{"cookies":[]}')
    env, has_master = _prepare_nlm_env()
    assert has_master is True
    assert "NOTEBOOKLM_AUTH_JSON" not in env
    assert "NOTEBOOKLM_MASTER_TOKEN_JSON" not in env
    token_file = tmp_path / "nlm_home" / "profiles" / "default" / "master_token.json"
    assert token_file.exists()
    assert (token_file.stat().st_mode & 0o777) == 0o600


def test_monthly_notebook_and_merged_source(tmp_path: Path):
    from tiktok_automation.notebooklm_runner import build_merged_source_file, get_monthly_notebook_title

    cfg = load_config()
    assert cfg["notebooklm"]["notebook_scope"] == "monthly"
    assert cfg["notebooklm"]["merge_sources_into_one"] is True
    assert get_monthly_notebook_title("2027-01-05") == "Bấm Bừa Mà Hay - 2027-01"

    day_dir = tmp_path / "2027-01-05"
    day_dir.mkdir()
    (day_dir / "01_Noi_dung_chuyen_sau.txt").write_text("Kiến thức A", encoding="utf-8")
    (day_dir / "02_Kich_ban_video.txt").write_text("Kịch bản B", encoding="utf-8")
    (day_dir / "03_Storyboard.txt").write_text("Storyboard C", encoding="utf-8")

    merged = build_merged_source_file(day_dir, "2027-01-05", "Kiểm tra iOS trên iPhone")
    assert merged.name == "2027-01-05_Kiem_tra_iOS_tren_iPhone.txt"
    content = merged.read_text(encoding="utf-8")
    assert "Kiến thức A" in content and "Kịch bản B" in content and "Storyboard C" in content
