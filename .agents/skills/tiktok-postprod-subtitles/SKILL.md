---
name: tiktok-postprod-subtitles
description: Normalizes Mode A (NotebookLM) or Mode B (Phone UI) videos into TikTok-ready 1080x1920 9:16 H.264/AAC MP4, auto-trims trailing NotebookLM logo outro cards via FFmpeg, and burns Red-White-Black rounded pill subtitles with faster-whisper timestamps.
---
# TikTok Post-Production, Outro Trimming & Pill Subtitles

Shared post-production stage in `tiktok_automation/postprod.py`.

## Guarantees

- **Output format:** MP4, `1080x1920` (`9:16`), `30fps`, `H.264` (`yuv420p`), `AAC` `192k`, `+faststart`.
- **Automatic NotebookLM Outro Trim (`trim_outro=True` on Mode A):**
  - `detect_and_trim_notebooklm_outro` scans the last 5 seconds at 4fps to locate the pure-white trailing `Gemini Notebook` logo splash and trims it cleanly with FFmpeg.
  - Records `outro_trim.outro_trimmed` in `10_Bao_cao.json`. If no clean white outro is detected (`outro_trimmed: false`), keeps the video uncut and informs the user to trim manually before posting.
- **16:9 Handling (NotebookLM Explainer):** Composites uncropped 16:9 video centered over a darkened blurred 9:16 background — never crops text or stretches video.
- **Subtitles (Red – White – Black Pill Style):**
  - Obsidian dark pill (`rgba(11, 13, 18, 240)`), tech-red border (`rgba(225, 29, 46, 235)`), crisp white text + `#FF4D57` keyword highlight at `y = 9.5%`.
  - Uses half-open intervals `gte(t,start)*lt(t,end)` so consecutive pills never double-render on boundary frames.
  - For NotebookLM `Short` (which already embeds synced Vietnamese subtitles), skips burning duplicate pills by default unless `--force-subtitles` is passed.
