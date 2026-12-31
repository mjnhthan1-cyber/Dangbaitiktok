"""Hybrid Mode A+B Composer: NotebookLM natural voice/BGM + Whisper exact timestamps + 1:1 synced Phone UI Simulator."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .phone_simulator import render_phone_video
from .postprod import detect_and_trim_notebooklm_outro, probe_video, run_postprod
from .validator import assert_spec_valid


def build_hybrid_video(
    nlm_video_path: Path,
    scenes: list[dict[str, Any]],
    scene_windows: list[tuple[float, float]],
    out_mp4: Path,
    work_dir: Path,
    platform: str = "ios",
    reference_script: str | None = None,
    trim_outro: bool = True,
    spec: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compose a 1080x1920 TikTok video using NotebookLM's real voice/BGM synced 1:1 to exact Phone UI scenes.

    Args:
        nlm_video_path: Path to downloaded `06_Video_NotebookLM.mp4`.
        scenes: List of Phone UI scene dicts (one per UI tap/screen).
        scene_windows: List of `(start_sec, end_sec)` tuples matching NotebookLM's spoken timestamps.
        out_mp4: Final `07_Video_TikTok.mp4` output path.
        work_dir: Working directory for intermediate trimmed audio/video.
        platform: `"ios"` or `"android"`.
        reference_script: Clean Vietnamese script matching NotebookLM's spoken words for typo-free pill subtitles.
        trim_outro: Whether to auto-trim NotebookLM's trailing logo outro before extracting audio.
        spec: Optional full spec dict; if provided, runs Pre-Render Validator against `scene_windows` before rendering.
    """
    if spec is not None:
        assert_spec_valid(spec, scene_windows=scene_windows)
    if len(scenes) != len(scene_windows):
        raise ValueError(f"scenes ({len(scenes)}) and scene_windows ({len(scene_windows)}) must have equal length")

    work_dir.mkdir(parents=True, exist_ok=True)
    audio_source = nlm_video_path
    trim_info: dict[str, Any] = {"outro_trimmed": False, "reason": "disabled"}

    if trim_outro:
        trimmed_nlm = work_dir / "nlm_outro_trimmed.mp4"
        trim_info = detect_and_trim_notebooklm_outro(nlm_video_path, trimmed_nlm, work_dir)
        if trim_info.get("outro_trimmed") and trimmed_nlm.exists():
            audio_source = trimmed_nlm

    meta = probe_video(audio_source)
    total_dur = float(meta["duration"])

    # Extract NotebookLM's natural voice + BGM audio cleanly
    nlm_audio = work_dir / "nlm_master_audio.m4a"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_source),
            "-vn",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(nlm_audio),
        ],
        check=True,
        capture_output=True,
    )

    scene_timings: list[dict[str, Any]] = []
    for idx, (sc, (s_start, s_end)) in enumerate(zip(scenes, scene_windows)):
        # Snap last scene end to exact audio duration so audio is never clipped
        end_clamped = total_dur if idx == len(scenes) - 1 else min(total_dur, float(s_end))
        dur = max(0.3, round(end_clamped - float(s_start), 3))
        scene_timings.append(
            {
                "id": sc.get("id", f"scene_{idx+1:02d}"),
                "start": round(float(s_start), 3),
                "end": round(end_clamped, 3),
                "duration": dur,
            }
        )

    raw_hybrid = work_dir / "hybrid_ui_raw.mp4"
    render_phone_video(
        scenes=scenes,
        scene_timings=scene_timings,
        master_audio=nlm_audio,
        out_mp4=raw_hybrid,
        work_dir=work_dir,
        platform=platform,
    )

    pp = run_postprod(
        input_mp4=raw_hybrid,
        out_mp4=out_mp4,
        work_dir=work_dir,
        reference_script=reference_script,
        add_subtitles=True,
        trim_outro=False,  # Already trimmed on NotebookLM source before audio extraction
    )

    summary = {
        "mode": "hybrid_notebooklm_voice_plus_exact_ui",
        "nlm_source": str(nlm_video_path),
        "outro_trim": trim_info,
        "audio_duration_sec": total_dur,
        "scene_timings": scene_timings,
        "postprod": pp,
    }
    (work_dir / "hybrid_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary
