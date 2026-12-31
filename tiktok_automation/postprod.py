"""Shared post-production for Mode A (NotebookLM) & Mode B (Phone Simulator).

Handles:
- FFprobe verification
- 16:9 -> 9:16 non-destructive blurred-background framing (never crops text, preserves AI watermark)
- 1080x1920, 30fps, H.264 / AAC normalization
- faster-whisper word-level transcription + Vietnamese script spelling alignment
- @tombietne-style dark-navy rounded pill subtitles with bright cyan keyword highlighting
"""

from __future__ import annotations

import json
import re
import subprocess
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import find_vietnamese_bold_font, load_config

VI_STOPWORDS = {
    "và", "là", "của", "cho", "với", "để", "nên", "thì", "mà", "nhưng",
    "rồi", "khi", "trong", "trên", "dưới", "ở", "từ", "về", "vào", "ra",
    "bạn", "họ", "nó", "đó", "này", "kia", "những", "các", "một", "hay",
    "hoặc", "đã", "đang", "sẽ", "vẫn", "cũng", "chỉ", "cần", "luôn", "nha",
    "nhé", "vậy", "giờ", "ai", "người", "nếu", "dù", "lại", "có", "bị",
    "được", "làm", "đi", "tới", "bấm", "chọn", "mở",
}


def probe_video(video_path: Path) -> dict[str, Any]:
    """Inspect video and audio streams with ffprobe."""
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    raw = json.loads(res.stdout)
    v_stream = next((s for s in raw.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in raw.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = raw.get("format", {})
    w = int(v_stream["width"]) if v_stream else 0
    h = int(v_stream["height"]) if v_stream else 0
    return {
        "path": str(video_path),
        "duration": round(float(fmt.get("duration", 0.0)), 2),
        "size_bytes": int(fmt.get("size", 0)),
        "width": w,
        "height": h,
        "aspect_ratio": round(w / h, 4) if h else 0.0,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "has_audio": a_stream is not None,
    }


def normalize_to_tiktok_9x16(input_mp4: Path, out_mp4: Path) -> Path:
    """Normalize any vertical or 16:9 horizontal video into 1080x1920 9:16 H.264/AAC."""
    cfg = load_config()["video"]
    w_t, h_t, fps = int(cfg["width"]), int(cfg["height"]), int(cfg["fps"])
    meta = probe_video(input_mp4)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if meta["width"] == w_t and meta["height"] == h_t and meta["video_codec"] == "h264":
        # Already exact target geometry; fast copy if audio is AAC
        if meta["audio_codec"] == "aac":
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(input_mp4), "-c", "copy", str(out_mp4)],
                capture_output=True,
                check=True,
            )
            return out_mp4

    if meta["width"] > meta["height"]:
        # Landscape (e.g. NotebookLM Explainer 16:9): blurred background + uncropped center 16:9
        # Keeps all text and mandatory AI watermark intact without stretching or cropping.
        vf = (
            f"[0:v]scale={w_t}:{h_t}:force_original_aspect_ratio=increase,"
            f"crop={w_t}:{h_t},boxblur=28:8,eq=brightness=-0.12:saturation=0.9[bg];"
            f"[0:v]scale={w_t}:-2:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},format={cfg['pixel_format']}[v]"
        )
        cmd = [
            "ffmpeg", "-y", "-i", str(input_mp4),
            "-filter_complex", vf,
            "-map", "[v]", "-map", "0:a?",
            "-c:v", cfg["video_codec"], "-preset", "medium", "-crf", str(cfg["crf"]),
            "-c:a", cfg["audio_codec"], "-b:a", cfg["audio_bitrate"],
            "-movflags", "+faststart",
            str(out_mp4),
        ]
    else:
        vf = (
            f"scale={w_t}:{h_t}:force_original_aspect_ratio=decrease,"
            f"pad={w_t}:{h_t}:(ow-iw)/2:(oh-ih)/2:color=#0b1220,"
            f"fps={fps},format={cfg['pixel_format']}"
        )
        cmd = [
            "ffmpeg", "-y", "-i", str(input_mp4),
            "-vf", vf,
            "-c:v", cfg["video_codec"], "-preset", "medium", "-crf", str(cfg["crf"]),
            "-c:a", cfg["audio_codec"], "-b:a", cfg["audio_bitrate"],
            "-movflags", "+faststart",
            str(out_mp4),
        ]
    subprocess.run(cmd, capture_output=True, check=True)
    return out_mp4


def _strip_accents_lower(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    cleaned = "".join(c for c in nfkd if not unicodedata.combining(c))
    cleaned = cleaned.replace("đ", "d")
    return re.sub(r"[^a-z0-9]", "", cleaned)


def decode_audio_ffmpeg_16k(media_path: Path):
    """Decode any audio/video file to 16kHz mono float32 numpy array via FFmpeg."""
    import numpy as np

    res = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(media_path),
            "-f",
            "f32le",
            "-acodec",
            "pcm_f32le",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return np.frombuffer(res.stdout, dtype=np.float32)


def extract_whisper_words(media_path: Path, model_name: str = "small") -> list[dict[str, Any]]:
    """Run faster-whisper with Vietnamese word-level timestamps."""
    from faster_whisper import WhisperModel

    audio_arr = decode_audio_ffmpeg_16k(media_path)
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        audio_arr,
        language="vi",
        word_timestamps=True,
        vad_filter=True,
    )
    words: list[dict[str, Any]] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            tok = w.word.strip()
            if tok:
                words.append(
                    {
                        "word": tok,
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                    }
                )
    return words


def align_words_to_reference_script(
    whisper_words: list[dict[str, Any]],
    reference_text: str,
) -> list[dict[str, Any]]:
    """Preserve faster-whisper timing while correcting tech/Vietnamese spelling from known script."""
    ref_tokens = [t for t in reference_text.split() if t.strip()]
    if not ref_tokens or not whisper_words:
        return whisper_words

    w_norm = [_strip_accents_lower(w["word"]) for w in whisper_words]
    r_norm = [_strip_accents_lower(t) for t in ref_tokens]
    matcher = SequenceMatcher(None, w_norm, r_norm, autojunk=False)

    aligned: list[dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for wi, rj in zip(range(i1, i2), range(j1, j2)):
                aligned.append(
                    {
                        "word": ref_tokens[rj],
                        "start": whisper_words[wi]["start"],
                        "end": whisper_words[wi]["end"],
                    }
                )
        elif tag == "replace":
            span_start = whisper_words[i1]["start"]
            span_end = whisper_words[i2 - 1]["end"]
            count = j2 - j1
            step = max(0.05, (span_end - span_start) / max(1, count))
            for k, rj in enumerate(range(j1, j2)):
                s = round(span_start + k * step, 3)
                e = round(span_start + (k + 1) * step, 3)
                aligned.append({"word": ref_tokens[rj], "start": s, "end": e})
        elif tag == "insert":
            # Anchor briefly at neighbor timestamp
            anchor = whisper_words[min(i1, len(whisper_words) - 1)]["start"]
            for k, rj in enumerate(range(j1, j2)):
                aligned.append(
                    {
                        "word": ref_tokens[rj],
                        "start": round(anchor + k * 0.08, 3),
                        "end": round(anchor + (k + 1) * 0.08, 3),
                    }
                )
        # "delete" drops spurious ASR hallucinations not present in the script

    # Ensure strictly monotonic non-overlapping times
    for idx in range(len(aligned)):
        if aligned[idx]["end"] <= aligned[idx]["start"]:
            aligned[idx]["end"] = round(aligned[idx]["start"] + 0.12, 3)
        if idx > 0 and aligned[idx]["start"] < aligned[idx - 1]["end"]:
            mid = round((aligned[idx - 1]["end"] + aligned[idx]["start"]) / 2, 3)
            aligned[idx - 1]["end"] = max(aligned[idx - 1]["start"] + 0.05, mid)
            aligned[idx]["start"] = aligned[idx - 1]["end"]
            if aligned[idx]["end"] <= aligned[idx]["start"]:
                aligned[idx]["end"] = round(aligned[idx]["start"] + 0.12, 3)
    return aligned


def chunk_words_for_pills(
    words: list[dict[str, Any]],
    min_words: int = 2,
    max_words: int = 4,
    max_chars: int = 24,
) -> list[dict[str, Any]]:
    """Group word timestamps into rapid 2-4 word pill captions like @tombietne."""
    chunks: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []

    def flush() -> None:
        nonlocal buf
        if not buf:
            return
        tokens = [b["word"] for b in buf]
        # Pick 1-2 highest-signal words (non-stopword / tech term / longest) to highlight in cyan
        scored = []
        for idx, tok in enumerate(tokens):
            clean = re.sub(r"[^\wÀ-ỹ]", "", tok).lower()
            score = 0
            if clean and clean not in VI_STOPWORDS:
                score += len(clean) + 4
            if any(ch.isupper() for ch in tok[1:]) or any(ch.isdigit() for ch in tok):
                score += 6
            scored.append((score, idx))
        scored.sort(reverse=True)
        hi_indices: set[int] = set()
        if scored and scored[0][0] > 0:
            hi_indices.add(scored[0][1])
            if len(tokens) >= 3 and len(scored) > 1 and scored[1][0] >= 7:
                # Prefer adjacent highlight phrase for cleaner visual flow
                if abs(scored[1][1] - scored[0][1]) == 1:
                    hi_indices.add(scored[1][1])

        chunks.append(
            {
                "tokens": tokens,
                "words": [
                    {"word": b["word"], "start": b["start"], "end": b["end"]}
                    for b in buf
                ],
                "highlight_indices": sorted(hi_indices),
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
                "text": " ".join(tokens),
            }
        )
        buf = []

    for w in words:
        if buf:
            gap = w["start"] - buf[-1]["end"]
            projected_len = sum(len(x["word"]) for x in buf) + len(buf) + len(w["word"])
            prev_ends_punct = bool(re.search(r"[.!?,;:]$", buf[-1]["word"]))
            if (
                len(buf) >= max_words
                or projected_len > max_chars
                or gap > 0.35
                or (prev_ends_punct and len(buf) >= min_words)
            ):
                flush()
        buf.append(w)
        if re.search(r"[.!?]$", w["word"]) and len(buf) >= 1:
            flush()
    flush()

    # Smooth micro-gaps between consecutive pills so caption box never flickers
    for i in range(len(chunks) - 1):
        gap = chunks[i + 1]["start"] - chunks[i]["end"]
        if 0 < gap < 0.25:
            chunks[i]["end"] = chunks[i + 1]["start"]
        elif chunks[i]["end"] > chunks[i + 1]["start"]:
            chunks[i]["end"] = chunks[i + 1]["start"]
    return chunks


def render_pill_png(
    tokens: list[str],
    highlight_indices: list[int],
    out_png: Path,
    font_path: str,
    sub_cfg: dict[str, Any],
    active_word_idx: int | None = None,
) -> Path:
    """Render a crisp transparent RGBA rounded-pill caption image (supports Word-by-Word Karaoke highlight)."""
    font_size = int(sub_cfg.get("font_size", 50))
    pad_x = int(sub_cfg.get("padding_x", 34))
    pad_y = int(sub_cfg.get("padding_y", 18))
    radius = int(sub_cfg.get("border_radius", 22))
    bg_rgba = tuple(sub_cfg.get("box_bg_rgba", [10, 25, 47, 232]))
    border_rgba = tuple(sub_cfg.get("box_border_rgba", [76, 175, 255, 220]))
    text_rgba = tuple(sub_cfg.get("text_color_rgba", [255, 255, 255, 255]))
    hi_rgba = tuple(sub_cfg.get("highlight_color_rgba", [225, 29, 46, 255]))
    karaoke_bg_rgba = tuple(sub_cfg.get("karaoke_active_bg_rgba", [225, 29, 46, 245]))
    karaoke_text_rgba = tuple(sub_cfg.get("karaoke_active_text_rgba", [255, 255, 255, 255]))
    karaoke_dim_rgba = tuple(sub_cfg.get("karaoke_inactive_text_rgba", [226, 232, 240, 235]))

    font = ImageFont.truetype(font_path, font_size)
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    d_draw = ImageDraw.Draw(dummy)

    space_w = d_draw.textlength(" ", font=font)
    token_widths = [d_draw.textlength(t, font=font) for t in tokens]
    total_text_w = sum(token_widths) + space_w * max(0, len(tokens) - 1)
    ascent, descent = font.getmetrics()
    text_h = ascent + descent

    box_w = int(round(total_text_w + pad_x * 2))
    box_h = int(round(text_h + pad_y * 2))
    margin = 20
    canvas_w = box_w + margin * 2
    canvas_h = box_h + margin * 2

    # Soft shadow layer
    shadow = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle(
        [margin, margin + 6, margin + box_w, margin + box_h + 6],
        radius=radius,
        fill=(0, 0, 0, 145),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=8))

    # Main pill layer
    pill = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    p_draw = ImageDraw.Draw(pill)
    p_draw.rounded_rectangle(
        [margin, margin, margin + box_w, margin + box_h],
        radius=radius,
        fill=bg_rgba,
        outline=border_rgba,
        width=3,
    )

    x = margin + pad_x
    y = margin + pad_y
    hi_set = set(highlight_indices)
    for idx, (tok, tw) in enumerate(zip(tokens, token_widths)):
        if active_word_idx is not None:
            if idx == active_word_idx:
                # Word-by-word karaoke active red badge
                p_draw.rounded_rectangle(
                    [x - 8, y - 5, x + tw + 8, y + text_h + 5],
                    radius=12,
                    fill=karaoke_bg_rgba,
                )
                color = karaoke_text_rgba
            else:
                color = karaoke_dim_rgba
        else:
            color = hi_rgba if idx in hi_set else text_rgba
        # Subtle text shadow for legibility
        p_draw.text((x + 2, y + 2), tok, font=font, fill=(0, 0, 0, 160))
        p_draw.text((x, y), tok, font=font, fill=color)
        x += tw + space_w

    combined = Image.alpha_composite(shadow, pill)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    combined.save(out_png)
    return out_png


def burn_pill_subtitles(
    normalized_mp4: Path,
    chunks: list[dict[str, Any]],
    out_mp4: Path,
    work_dir: Path,
) -> Path:
    """Composite pill PNG overlays onto normalized 1080x1920 video in one FFmpeg pass (supports word-by-word karaoke)."""
    cfg = load_config()
    v_cfg = cfg["video"]
    sub_cfg = cfg["subtitles"]
    font_path = find_vietnamese_bold_font()
    y_pos = int(round(int(v_cfg["height"]) * float(sub_cfg.get("position_y_ratio", 0.135))))
    karaoke_mode = bool(sub_cfg.get("karaoke_mode", True))

    pills_dir = work_dir / "pills"
    pills_dir.mkdir(parents=True, exist_ok=True)

    if not chunks:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(normalized_mp4), "-c", "copy", str(out_mp4)],
            capture_output=True,
            check=True,
        )
        return out_mp4

    inputs = ["-i", str(normalized_mp4)]
    filter_parts: list[str] = []
    prev_label = "0:v"
    img_idx = 0

    for ch_idx, ch in enumerate(chunks, start=1):
        ch_words = ch.get("words") or []
        if karaoke_mode and len(ch_words) == len(ch["tokens"]) and len(ch_words) >= 1:
            # Build contiguous per-word windows inside [ch.start, ch.end] so pill never flickers
            for w_idx, w_obj in enumerate(ch_words):
                w_start = ch["start"] if w_idx == 0 else max(ch["start"], float(w_obj["start"]))
                if w_idx == len(ch_words) - 1:
                    w_end = ch["end"]
                else:
                    next_start = float(ch_words[w_idx + 1]["start"])
                    w_end = min(ch["end"], max(w_start + 0.04, next_start))
                if w_end <= w_start:
                    continue
                img_idx += 1
                png_path = pills_dir / f"pill_{ch_idx:03d}_w{w_idx:02d}.png"
                render_pill_png(
                    ch["tokens"],
                    ch["highlight_indices"],
                    png_path,
                    font_path,
                    sub_cfg,
                    active_word_idx=w_idx,
                )
                inputs.extend(["-i", str(png_path)])
                out_label = f"v{img_idx}"
                filter_parts.append(
                    f"[{prev_label}][{img_idx}:v]overlay=(W-w)/2:{y_pos}:enable='gte(t,{w_start:.3f})*lt(t,{w_end:.3f})'[{out_label}]"
                )
                prev_label = out_label
        else:
            img_idx += 1
            png_path = pills_dir / f"pill_{ch_idx:03d}.png"
            render_pill_png(ch["tokens"], ch["highlight_indices"], png_path, font_path, sub_cfg)
            inputs.extend(["-i", str(png_path)])
            out_label = f"v{img_idx}"
            t_start = f"{ch['start']:.3f}"
            t_end = f"{ch['end']:.3f}"
            filter_parts.append(
                f"[{prev_label}][{img_idx}:v]overlay=(W-w)/2:{y_pos}:enable='gte(t,{t_start})*lt(t,{t_end})'[{out_label}]"
            )
            prev_label = out_label

    filter_script = work_dir / "subtitle_filter.txt"
    filter_script.write_text(";\n".join(filter_parts), encoding="utf-8")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex_script",
        str(filter_script),
        "-map",
        f"[{prev_label}]",
        "-map",
        "0:a?",
        "-c:v",
        v_cfg["video_codec"],
        "-preset",
        "medium",
        "-crf",
        str(v_cfg["crf"]),
        "-pix_fmt",
        v_cfg["pixel_format"],
        "-c:a",
        v_cfg["audio_codec"],
        "-b:a",
        v_cfg["audio_bitrate"],
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg subtitle burn failed: {res.stderr[-1200:]}")
    return out_mp4


def detect_and_trim_notebooklm_outro(
    input_mp4: Path,
    out_mp4: Path,
    work_dir: Path,
    scan_tail_sec: float = 5.0,
) -> dict[str, Any]:
    """Detect NotebookLM's trailing white logo outro card (last ~2-3.5s) and trim it cleanly via FFmpeg.

    Falls back to keeping the original video untouched if no clean white outro is detected.
    """
    meta = probe_video(input_mp4)
    duration = meta["duration"]
    if duration < 8.0:
        return {"outro_trimmed": False, "reason": "video_too_short", "output_path": str(input_mp4)}

    tail_start = max(0.0, duration - scan_tail_sec)
    tail_dir = work_dir / "outro_scan"
    tail_dir.mkdir(parents=True, exist_ok=True)
    for old in tail_dir.glob("frame_*.jpg"):
        old.unlink()

    sample_fps = 4
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{tail_start:.3f}",
            "-i",
            str(input_mp4),
            "-vf",
            f"fps={sample_fps},scale=180:-2",
            str(tail_dir / "frame_%03d.jpg"),
        ],
        capture_output=True,
        check=True,
    )
    frames = sorted(tail_dir.glob("frame_*.jpg"))
    if not frames:
        return {"outro_trimmed": False, "reason": "no_tail_frames", "output_path": str(input_mp4)}

    def classify_outro_frame(img_path: Path) -> str:
        im = Image.open(img_path).convert("RGB")
        pixels = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
        total = max(1, len(pixels))
        near_white = sum(1 for r, g, b in pixels if r >= 240 and g >= 240 and b >= 240)
        if (near_white / total) >= 0.88:
            return "light"
        near_dark_bg = sum(
            1 for r, g, b in pixels
            if (15 <= r <= 50 and 15 <= g <= 52 and 18 <= b <= 58 and max(r, g, b) - min(r, g, b) <= 14)
        )
        if (near_dark_bg / total) >= 0.88:
            return "dark"
        return "content"

    # Walk backwards from the end matching only the final frame's outro polarity (light or dark)
    kinds = [classify_outro_frame(f) for f in frames]
    tail_kind = kinds[-1]
    trailing_outro = 0
    if tail_kind in {"light", "dark"}:
        for k in reversed(kinds):
            if k == tail_kind:
                trailing_outro += 1
            else:
                break

    trimmed_sec = trailing_outro / sample_fps
    if trimmed_sec < 1.0 or trimmed_sec > 4.5:
        return {
            "outro_trimmed": False,
            "reason": f"no_clean_outro_detected (tail_kind={tail_kind}, dur={trimmed_sec:.2f}s)",
            "output_path": str(input_mp4),
        }

    # Cut right at the detected outro boundary so final spoken syllables are never clipped
    cut_at = max(1.0, round(duration - trimmed_sec, 2))
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_mp4),
            "-t",
            f"{cut_at:.2f}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ],
        capture_output=True,
        check=True,
    )
    return {
        "outro_trimmed": True,
        "original_duration": duration,
        "new_duration": cut_at,
        "trimmed_seconds": round(duration - cut_at, 2),
        "output_path": str(out_mp4),
    }


def run_postprod(
    input_mp4: Path,
    out_mp4: Path,
    work_dir: Path,
    reference_script: str | None = None,
    add_subtitles: bool = True,
    trim_outro: bool = False,
) -> dict[str, Any]:
    """Full post-production pipeline for Mode A (NotebookLM) or Mode B (Phone Simulator)."""
    cfg = load_config()
    sub_cfg = cfg["subtitles"]
    work_dir.mkdir(parents=True, exist_ok=True)

    source_for_norm = input_mp4
    outro_info: dict[str, Any] = {"outro_trimmed": False, "reason": "disabled"}
    if trim_outro:
        trimmed_mp4 = work_dir / "trimmed_no_outro.mp4"
        outro_info = detect_and_trim_notebooklm_outro(input_mp4, trimmed_mp4, work_dir)
        if outro_info.get("outro_trimmed"):
            source_for_norm = trimmed_mp4

    norm_mp4 = work_dir / "normalized_9x16.mp4"
    normalize_to_tiktok_9x16(source_for_norm, norm_mp4)

    chunks: list[dict[str, Any]] = []
    if add_subtitles:
        raw_words = extract_whisper_words(norm_mp4, model_name=sub_cfg.get("whisper_model", "small"))
        words = (
            align_words_to_reference_script(raw_words, reference_script)
            if reference_script
            else raw_words
        )
        min_w, max_w = sub_cfg.get("words_per_chunk", [2, 4])
        chunks = chunk_words_for_pills(words, min_words=int(min_w), max_words=int(max_w))
        (work_dir / "subtitles.json").write_text(
            json.dumps(chunks, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        burn_pill_subtitles(norm_mp4, chunks, out_mp4, work_dir)
    else:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(norm_mp4), "-c", "copy", str(out_mp4)],
            capture_output=True,
            check=True,
        )

    final_meta = probe_video(out_mp4)
    checks = {
        "resolution_1080x1920": final_meta["width"] == 1080 and final_meta["height"] == 1920,
        "codec_h264": final_meta["video_codec"] == "h264",
        "audio_aac": final_meta["audio_codec"] == "aac" and final_meta["has_audio"],
        "duration_under_60s": 5.0 <= final_meta["duration"] <= 60.0,
        "subtitles_burned": len(chunks) > 0 if add_subtitles else True,
    }
    return {
        "output_video": str(out_mp4),
        "probe": final_meta,
        "outro_trim": outro_info,
        "subtitle_chunks": len(chunks),
        "quality_checks": checks,
        "passed": all(checks.values()),
    }
