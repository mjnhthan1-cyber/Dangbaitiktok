"""Unit tests for Features A, B, C, D (viral-video-decomposer, Pre-Render Validator, Karaoke Subtitles, Watermark)."""

from __future__ import annotations

import json
from pathlib import Path

from tiktok_automation.config import find_vietnamese_bold_font
from tiktok_automation.phone_simulator import HTML_TEMPLATE
from tiktok_automation.postprod import chunk_words_for_pills, render_pill_png
from tiktok_automation.validator import validate_spec


def test_viral_decomposer_skill_exists() -> None:
    skill_path = Path(".agents/skills/viral-video-decomposer/SKILL.md")
    assert skill_path.exists()
    content = skill_path.read_text(encoding="utf-8")
    assert "viral-video-decomposer" in content
    assert "3-Second Hook" in content


def test_validator_passes_real_2027_01_02_spec() -> None:
    spec = json.loads(Path("TikTok_Automation/output/2027-01-02/_work/spec.json").read_text(encoding="utf-8"))
    res = validate_spec(spec)
    assert res["passed"] is True, res["errors"]


def test_validator_blocks_store_brand_missing_cta_and_bad_actions() -> None:
    bad_spec = {
        "title": "Mẹo FPT Shop test máy",
        "platform": "ios",
        "caption_pack": {"hashtags": ["#a", "#b", "#c"]},
        "scenes": [
            {
                "id": "s1",
                "platform": "android",
                "type": "settings_list",
                "rows": [{"title": "Cài đặt chung"}],
                "actions": [
                    {"at": 5.0, "type": "circle", "row": 3},
                    {"at": 1.0, "type": "toggle", "row": 0, "from": False, "to": True},
                ],
                "narration": "Test",
            },
            {
                "id": "s2",
                "platform": "ios",
                "type": "summary_cta",
                "narration": "Hết rồi nhé!",
            },
        ],
    }
    res = validate_spec(bad_spec, scene_windows=[(0.0, 2.0), (2.0, 4.0)])
    assert res["passed"] is False
    joined = " | ".join(res["errors"])
    assert "fpt shop" in joined.lower()
    assert "lệch hệ điều hành" in joined
    assert "vượt quá thời lượng cảnh" in joined
    assert "không phải công tắc" in joined
    assert "thiếu câu kết bắt buộc" in joined.lower()


def test_karaoke_word_highlight_pills(tmp_path: Path) -> None:
    words = [
        {"word": "Vào", "start": 0.0, "end": 0.3},
        {"word": "Cài", "start": 0.3, "end": 0.6},
        {"word": "đặt", "start": 0.6, "end": 0.9},
    ]
    chunks = chunk_words_for_pills(words)
    assert len(chunks) == 1
    assert len(chunks[0]["words"]) == 3

    out_png = tmp_path / "karaoke_w1.png"
    render_pill_png(
        tokens=chunks[0]["tokens"],
        highlight_indices=chunks[0]["highlight_indices"],
        out_png=out_png,
        font_path=find_vietnamese_bold_font(),
        sub_cfg={"karaoke_mode": True},
        active_word_idx=1,
    )
    assert out_png.exists() and out_png.stat().st_size > 1000


def test_safe_zone_brand_watermark_present_in_simulator() -> None:
    assert "brand-watermark" in HTML_TEMPLATE
    assert "watermark_handle" in HTML_TEMPLATE


def test_sfx_whoosh_and_action_event_collector(tmp_path: Path) -> None:
    from tiktok_automation.hybrid_composer import _collect_action_sfx_events
    from tiktok_automation.tts_sfx import generate_sfx

    w = tmp_path / "whoosh.wav"
    generate_sfx("whoosh", w)
    assert w.exists() and w.stat().st_size > 1000

    scenes = [
        {"id": "s1", "transition": "fade", "actions": [{"at": 1.0, "type": "tap", "row": 0}]},
        {"id": "s2", "transition": "push", "actions": [{"at": 0.5, "type": "toggle", "row": 1}]},
    ]
    timings = [{"start": 0.0, "end": 3.0}, {"start": 3.0, "end": 6.0}]
    ev = _collect_action_sfx_events(scenes, timings)
    assert (1.0, "tap") in ev
    assert (3.02, "whoosh") in ev
    assert (3.5, "toggle") in ev


def test_hook_visual_and_split_compare_scenes_registered() -> None:
    assert "renderHookVisualScene" in HTML_TEMPLATE
    assert "renderSplitCompareScene" in HTML_TEMPLATE
    assert "hook-visual-card" in HTML_TEMPLATE
    assert "split-compare-body" in HTML_TEMPLATE


def test_cinematic_broll_and_interactive_web_scenes_registered() -> None:
    assert 'scene.type === "full_broll"' in HTML_TEMPLATE
    assert "full-broll-bg" in HTML_TEMPLATE
    assert "renderICloudFindScene" in HTML_TEMPLATE
    assert "renderFaceIdBlockedScene" in HTML_TEMPLATE
    assert "safari-bar" in HTML_TEMPLATE
    assert "faceid-modal" in HTML_TEMPLATE


def test_three_viral_engagement_formulas_in_skills() -> None:
    for rel in [
        ".agents/skills/viral-video-decomposer/SKILL.md",
        ".agents/skills/vietnamese-tech-scriptwriter/SKILL.md",
        ".agents/skills/video-qa-auditor/SKILL.md",
    ]:
        text = Path(rel).read_text(encoding="utf-8")
        assert "Chuyển hóa nỗi đau" in text, rel
        assert "Hiệu ứng đám đông" in text, rel
        assert "Bộc lộ kết quả trước" in text, rel


def test_motion_action_kit_30fps_and_sfx(tmp_path: Path) -> None:
    from PIL import Image
    from tiktok_automation.hybrid_composer import _collect_action_sfx_events
    from tiktok_automation.phone_simulator import _extract_media_clip_frames
    from tiktok_automation.tts_sfx import generate_sfx

    for fn in (
        "renderIosClockLiveScene",
        "renderDoubleTapHapticScene",
        "renderDialerKeypadScene",
        "renderGestureSwipeScene",
        "renderFindMyShareFlowScene",
        "media_clip_overlay",
    ):
        assert fn in HTML_TEMPLATE

    for kind in ("haptic", "dtmf", "tick"):
        wp = tmp_path / f"{kind}.wav"
        generate_sfx(kind, wp)
        assert wp.exists() and wp.stat().st_size > 1000

    scenes = [
        {"id": "c1", "type": "ios_clock_live", "running": True},
        {"id": "c2", "type": "doubletap_haptic", "tap1_at": 0.4, "tap2_at": 0.7, "haptic_at": 0.8},
        {"id": "c3", "type": "dialer_keypad", "keys": [{"key": "*", "at": 0.2}, {"key": "#", "at": 0.5}], "show_imei_at": 1.2},
        {"id": "c4", "type": "gesture_swipe", "mode": "power_off", "start_at": 0.3},
    ]
    timings = [
        {"start": 0.0, "end": 2.0, "duration": 2.0},
        {"start": 2.0, "end": 4.0, "duration": 2.0},
        {"start": 4.0, "end": 6.0, "duration": 2.0},
        {"start": 6.0, "end": 8.0, "duration": 2.0},
    ]
    ev = _collect_action_sfx_events(scenes, timings)
    kinds = [k for _, k in ev]
    assert "tick" in kinds
    assert "tap" in kinds
    assert "haptic" in kinds
    assert "dtmf" in kinds
    assert "whoosh" in kinds

    # Create a real 2-frame animated GIF and verify media_clip extractor decodes 6 exact 1080x1920 frames
    gif_path = tmp_path / "demo.gif"
    f1 = Image.new("RGB", (320, 568), (225, 29, 46))
    f2 = Image.new("RGB", (320, 568), (11, 13, 18))
    f1.save(gif_path, save_all=True, append_images=[f2], duration=100, loop=0)
    frames = _extract_media_clip_frames(str(gif_path), n_frames=6, fps=10, width=1080, height=1920, work_dir=tmp_path)
    assert len(frames) == 6
    assert all(len(b) > 2000 for b in frames)



