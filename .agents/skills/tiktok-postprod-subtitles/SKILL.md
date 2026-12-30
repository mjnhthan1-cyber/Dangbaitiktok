---
name: tiktok-postprod-subtitles
description: Normalizes any Mode A (NotebookLM 16:9 or 9:16) or Mode B video into TikTok-ready 1080x1920 9:16 H.264/AAC MP4 and burns @tombietne-style dark-navy rounded pill subtitles with cyan keyword highlights using faster-whisper timestamps.
---
# TikTok Post-Production & Pill Subtitles

Shared quality & subtitle stage implemented in `tiktok_automation/postprod.py`.

## Guarantees

- **Output format:** MP4, `1080x1920` (`9:16`), `30fps`, `H.264` (`yuv420p`), `AAC` `192k`, `+faststart`.
- **16:9 Handling (NotebookLM Explainer):** Never crops text, never stretches, and never removes mandatory AI watermarks — composites uncropped 16:9 center video over a darkened blurred 9:16 background.
- **Subtitle Timing & Style:**
  - Transcribes audio with `faster-whisper` (`language="vi"`, `word_timestamps=True`).
  - When a known script is passed (Mode B), aligns timestamps to exact Vietnamese/brand spelling.
  - When processing a NotebookLM video (Mode A), uses `faster-whisper` output directly since NotebookLM paraphrases narration.
  - Chunks into rapid 2–4 word bursts rendered as transparent Pillow RGBA rounded pill boxes (`rgba(10, 25, 47, 232)` with cyan border and `#38C8FF` keyword highlights) positioned at `y = 13.5%`.

## Commands

```bash
# Mode A Phase 2 (from Google Drive URL of 06_Video_NotebookLM.mp4)
python3 -m tiktok_automation.cli postprod-notebooklm --drive-url "<Drive URL>" --push-drive

# Mode A Phase 2 (from local file)
python3 -m tiktok_automation.cli postprod-notebooklm --input-file path/to/06_Video_NotebookLM.mp4
```

Always inspect the resulting `10_Bao_cao.json` and review `07_Video_TikTok.mp4` via `view_file` before delivery.
