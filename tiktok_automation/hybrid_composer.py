"""Hybrid Mode A+B Composer: NotebookLM natural voice/BGM + Whisper exact timestamps + 1:1 synced Phone UI Simulator."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from .phone_simulator import render_phone_video
from .postprod import detect_and_trim_notebooklm_outro, probe_video, run_postprod
from .tts_sfx import generate_sfx
from .validator import assert_spec_valid


def _collect_action_sfx_events(
    scenes: list[dict[str, Any]],
    scene_timings: list[dict[str, Any]],
) -> list[tuple[float, str]]:
    """Collect (absolute_sec, sfx_kind) pairs from Kiểu A actions, Motion Action Kit scenes, and slide transitions."""
    events: list[tuple[float, str]] = []
    for idx, (sc, timing) in enumerate(zip(scenes, scene_timings)):
        base_t = float(timing["start"])
        dur = float(timing.get("duration", float(timing["end"]) - base_t))
        stype = sc.get("type", "")
        if idx > 0 and sc.get("transition") in {"push", "pop"}:
            events.append((round(base_t + 0.02, 3), "whoosh"))
        for act in sc.get("actions") or []:
            atype = act.get("type")
            at_abs = round(base_t + float(act.get("at", 0.0)), 3)
            if atype == "tap":
                events.append((at_abs, "tap"))
            elif atype == "toggle":
                events.append((at_abs, "toggle"))
        if stype == "dialer_keypad":
            for k in sc.get("keys") or []:
                at_val = float(k.get("at", 0.0))
                if 0.0 <= at_val < dur:
                    events.append((round(base_t + at_val, 3), "dtmf"))
            imei_at = sc.get("show_imei_at")
            if isinstance(imei_at, (int, float)) and 0.0 <= float(imei_at) < dur:
                events.append((round(base_t + float(imei_at), 3), "whoosh"))
        elif stype == "doubletap_haptic":
            for field, kind in (("tap1_at", "tap"), ("tap2_at", "tap"), ("haptic_at", "haptic")):
                val = sc.get(field)
                if isinstance(val, (int, float)) and 0.0 <= float(val) < dur:
                    events.append((round(base_t + float(val), 3), kind))
        elif stype == "ios_clock_live" and sc.get("running", True):
            t_cur = 0.25
            while t_cur < dur - 0.15:
                events.append((round(base_t + t_cur, 3), "tick"))
                t_cur += 0.65
        elif stype == "gesture_swipe":
            sw_at = float(sc.get("start_at", 0.3))
            if 0.0 <= sw_at < dur:
                events.append((round(base_t + sw_at, 3), "whoosh"))
        elif stype == "findmy_share_flow":
            for field, kind in (("tap_at", "tap"), ("send_at", "tap"), ("accept_at", "tap"), ("forever_at", "success")):
                val = sc.get(field)
                if isinstance(val, (int, float)) and 0.0 <= float(val) < dur:
                    events.append((round(base_t + float(val), 3), kind))
    return events


def _mix_sfx_and_loudnorm(
    base_audio: Path,
    sfx_events: list[tuple[float, str]],
    out_audio: Path,
    work_dir: Path,
    sfx_gain_db: float = -16.0,
    apply_loudnorm: bool = True,
) -> Path:
    """Mix subtle procedural UI SFX at exact timestamps and normalize to TikTok -14 LUFS."""
    sfx_dir = work_dir / "sfx_cache"
    sfx_dir.mkdir(parents=True, exist_ok=True)

    inputs = ["-i", str(base_audio)]
    filter_parts: list[str] = ["[0:a]aresample=44100[base]"]
    mix_labels = ["[base]"]

    cached_wavs: dict[str, Path] = {}
    for i, (ts, kind) in enumerate(sfx_events, start=1):
        if kind not in cached_wavs:
            wp = sfx_dir / f"{kind}.wav"
            generate_sfx(kind, wp)
            cached_wavs[kind] = wp
        inputs.extend(["-i", str(cached_wavs[kind])])
        delay_ms = max(0, int(round(ts * 1000)))
        lbl = f"s{i}"
        filter_parts.append(
            f"[{i}:a]volume={sfx_gain_db}dB,adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        mix_labels.append(f"[{lbl}]")

    if len(mix_labels) > 1:
        amix = f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[mixed]"
        filter_parts.append(amix)
        last_lbl = "[mixed]"
    else:
        last_lbl = "[base]"

    if apply_loudnorm:
        filter_parts.append(f"{last_lbl}loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
        final_map = "[aout]"
    else:
        final_map = last_lbl

    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        final_map,
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out_audio),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_audio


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
    mix_ui_sfx: bool = True,
    apply_loudnorm: bool = True,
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
        mix_ui_sfx: Whether to layer subtle -16dB tap/toggle/whoosh SFX at exact Kiểu A action timestamps.
        apply_loudnorm: Whether to apply TikTok -14 LUFS loudness normalization.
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
    nlm_raw_audio = work_dir / "nlm_raw_audio.m4a"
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
            str(nlm_raw_audio),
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

    sfx_events = _collect_action_sfx_events(scenes, scene_timings) if mix_ui_sfx else []
    master_audio = work_dir / "nlm_master_audio.m4a"
    if sfx_events or apply_loudnorm:
        _mix_sfx_and_loudnorm(
            base_audio=nlm_raw_audio,
            sfx_events=sfx_events,
            out_audio=master_audio,
            work_dir=work_dir,
            apply_loudnorm=apply_loudnorm,
        )
    else:
        master_audio = nlm_raw_audio

    raw_hybrid = work_dir / "hybrid_ui_raw.mp4"
    render_phone_video(
        scenes=scenes,
        scene_timings=scene_timings,
        master_audio=master_audio,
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
