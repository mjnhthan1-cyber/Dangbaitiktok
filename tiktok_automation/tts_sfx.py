"""Vietnamese female TTS (edge-tts) and procedural UI sound effects."""

from __future__ import annotations

import asyncio
import math
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts

from .config import load_config


def probe_duration(media_path: Path) -> float:
    """Return duration in seconds using ffprobe."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip())


async def _synthesize_one(
    text: str,
    out_mp3: Path,
    voice: str,
    rate: str,
    pitch: str,
) -> list[dict[str, Any]]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    word_events: list[dict[str, Any]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start = chunk["offset"] / 10_000_000.0
                dur = chunk["duration"] / 10_000_000.0
                word_events.append(
                    {
                        "word": chunk["text"],
                        "start": round(start, 3),
                        "end": round(start + dur, 3),
                    }
                )
    return word_events


def synthesize_tts(
    text: str,
    out_mp3: Path,
    voice: str | None = None,
    rate: str | None = None,
    pitch: str | None = None,
) -> dict[str, Any]:
    """Synthesize Vietnamese speech with edge-tts (defaults to female HoaiMyNeural)."""
    cfg = load_config()["voice"]
    v = voice or cfg["voice_name"]
    r = rate or cfg.get("rate", "+8%")
    p = pitch or cfg.get("pitch", "+0Hz")
    words = asyncio.run(_synthesize_one(text, out_mp3, v, r, p))
    duration = probe_duration(out_mp3)
    return {
        "audio_path": str(out_mp3),
        "voice": v,
        "duration": round(duration, 3),
        "word_events": words,
    }


def _write_wav(samples: list[float], out_wav: Path, sample_rate: int = 44100) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))
    return out_wav


def generate_sfx(kind: str, out_wav: Path, sample_rate: int = 44100) -> Path:
    """Generate clean, copyright-free procedural UI SFX WAV files."""
    if kind == "tap":
        dur = 0.08
        n = int(sample_rate * dur)
        samples = [
            0.35 * math.exp(-t * 55) * math.sin(2 * math.pi * (950 - 300 * t / dur) * t)
            for i in range(n)
            for t in (i / sample_rate,)
        ]
    elif kind == "toggle":
        dur = 0.14
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            freq = 620 + 480 * (t / dur)
            env = math.exp(-t * 28) * min(1.0, t / 0.008)
            samples.append(0.32 * env * math.sin(2 * math.pi * freq * t))
    elif kind == "alert":
        dur = 0.28
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 11) * min(1.0, t / 0.01)
            tone = 0.6 * math.sin(2 * math.pi * 440 * t) + 0.4 * math.sin(2 * math.pi * 330 * t)
            samples.append(0.28 * env * tone)
    elif kind == "radar":
        dur = 0.35
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 9) * min(1.0, t / 0.015)
            samples.append(0.25 * env * math.sin(2 * math.pi * 1180 * t))
    elif kind == "success":
        dur = 0.32
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            freq = 587.33 if t < 0.12 else 880.0
            local_t = t if t < 0.12 else (t - 0.12)
            env = math.exp(-local_t * 14) * min(1.0, local_t / 0.008)
            samples.append(0.30 * env * math.sin(2 * math.pi * freq * t))
    elif kind == "whoosh":
        dur = 0.16
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            norm = t / dur
            env = math.sin(math.pi * norm) * 0.22
            # Soft airy pitch sweep for iOS/Android page slide
            freq = 320 + 520 * (1.0 - norm)
            samples.append(env * math.sin(2 * math.pi * freq * t))
    elif kind == "haptic":
        # Crisp iPhone Taptic Engine low-frequency thump-buzz (95ms)
        dur = 0.095
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            env = math.exp(-t * 36) * min(1.0, t / 0.005)
            tone = 0.72 * math.sin(2 * math.pi * 135 * t) + 0.28 * math.sin(2 * math.pi * 270 * t)
            samples.append(0.45 * env * tone)
    elif kind == "dtmf":
        # Clean dual-tone iOS keypad dial beep (85ms)
        dur = 0.085
        n = int(sample_rate * dur)
        samples = []
        for i in range(n):
            t = i / sample_rate
            env = min(1.0, t / 0.006) * min(1.0, (dur - t) / 0.012)
            tone = 0.5 * math.sin(2 * math.pi * 852 * t) + 0.5 * math.sin(2 * math.pi * 1336 * t)
            samples.append(0.28 * max(0.0, env) * tone)
    elif kind == "tick":
        # Subtle crisp mechanical watch second-hand tick (35ms)
        dur = 0.035
        n = int(sample_rate * dur)
        samples = [
            0.24 * math.exp(-t * 140) * math.sin(2 * math.pi * 1850 * t)
            for i in range(n)
            for t in (i / sample_rate,)
        ]
    else:
        dur = 0.06
        n = int(sample_rate * dur)
        samples = [0.0] * n
    return _write_wav(samples, out_wav, sample_rate=sample_rate)


def build_voice_and_sfx_track(
    scenes: list[dict[str, Any]],
    work_dir: Path,
    voice: str | None = None,
) -> dict[str, Any]:
    """Synthesize per-scene TTS + mix optional UI SFX into a unified master WAV track."""
    audio_dir = work_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    scene_timings: list[dict[str, Any]] = []
    concat_parts: list[Path] = []
    sfx_events: list[tuple[float, Path]] = []
    cursor = 0.0

    for idx, scene in enumerate(scenes):
        narration = scene["narration"].strip()
        mp3_path = audio_dir / f"scene_{idx:02d}.mp3"
        wav_path = audio_dir / f"scene_{idx:02d}.wav"
        tts_res = synthesize_tts(narration, mp3_path, voice=voice)
        pause = float(scene.get("pause_after", 0.18))

        # Convert scene TTS to 44.1kHz stereo WAV with exact trailing pause
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(mp3_path),
                "-af",
                f"apad=pad_dur={pause:.3f}",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(wav_path),
            ],
            capture_output=True,
            check=True,
        )
        scene_dur = probe_duration(wav_path)
        start_t = cursor
        end_t = cursor + scene_dur
        cursor = end_t

        sfx_kind = scene.get("sfx")
        if sfx_kind:
            sfx_offset = float(scene.get("sfx_at_ratio", 0.45)) * tts_res["duration"]
            sfx_path = audio_dir / f"sfx_{idx:02d}_{sfx_kind}.wav"
            generate_sfx(sfx_kind, sfx_path)
            sfx_events.append((start_t + sfx_offset, sfx_path))

        scene_timings.append(
            {
                "index": idx,
                "id": scene.get("id", f"scene_{idx:02d}"),
                "start": round(start_t, 3),
                "end": round(end_t, 3),
                "duration": round(scene_dur, 3),
                "narration": narration,
                "word_events": [
                    {
                        "word": w["word"],
                        "start": round(w["start"] + start_t, 3),
                        "end": round(w["end"] + start_t, 3),
                    }
                    for w in tts_res["word_events"]
                ],
            }
        )
        concat_parts.append(wav_path)

    # Concatenate voice parts cleanly
    concat_list = audio_dir / "voice_concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in concat_parts) + "\n",
        encoding="utf-8",
    )
    voice_master = audio_dir / "voice_master.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c:a",
            "pcm_s16le",
            str(voice_master),
        ],
        capture_output=True,
        check=True,
    )

    final_master = audio_dir / "master_audio.wav"
    if not sfx_events:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(voice_master),
                "-af",
                "loudnorm=I=-15:TP=-1.5:LRA=9",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(final_master),
            ],
            capture_output=True,
            check=True,
        )
    else:
        inputs = ["-i", str(voice_master)]
        filter_lines = ["[0:a]volume=1.0[v0]"]
        mix_labels = ["[v0]"]
        for s_idx, (ts, sfx_path) in enumerate(sfx_events, start=1):
            inputs.extend(["-i", str(sfx_path)])
            delay_ms = max(0, int(round(ts * 1000)))
            filter_lines.append(
                f"[{s_idx}:a]aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms},volume=0.55[s{s_idx}]"
            )
            mix_labels.append(f"[s{s_idx}]")
        filter_lines.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            "loudnorm=I=-15:TP=-1.5:LRA=9[out]"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                *inputs,
                "-filter_complex",
                ";".join(filter_lines),
                "-map",
                "[out]",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(final_master),
            ],
            capture_output=True,
            check=True,
        )

    total_duration = probe_duration(final_master)
    return {
        "master_audio": str(final_master),
        "total_duration": round(total_duration, 3),
        "scenes": scene_timings,
    }
