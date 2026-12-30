---
name: tiktok-tip-pipeline
description: Orchestrates the end-to-end daily TikTok short-video workflow (<60s Vietnamese iPhone/Android tips) supporting both Mode A (NotebookLM via Google Drive) and Mode B (automated Vietnamese Phone UI Simulator + female edge-tts + faster-whisper pill subtitles). Use whenever the user sends a YouTube/TikTok/Google Drive link or a smartphone tip topic to produce today's TikTok video.
---
# TikTok Tip Pipeline (Mode A + Mode B)

Produce 1 verified, ready-to-upload Vietnamese TikTok video (< 60s) per day for the iPhone/Android tips niche. Never auto-publish to TikTok Studio; always stop at delivering the verified `07_Video_TikTok.mp4` + `08_Caption.txt` via Google Drive for manual upload.

## Steps

1. **Check daily quota & deduplication**:
   ```bash
   python3 -m tiktok_automation.cli intake "<source_url_or_topic>"
   ```
   - If `status == "duplicate"`, inform the user and stop.
   - If `status == "queued_for_next_day"`, confirm it was added to `TikTok_Automation/input/queue.json` and stop unless the user explicitly asks to override with `--force`.
   - If `accessible == false` (e.g., region-locked TikTok link), report clearly and ask the user for a Google Drive video link, transcript, or topic brief. Never guess video contents.

2. **Research & draft the full spec JSON**:
   - Follow `vietnamese-tech-scriptwriter` to verify exact Vietnamese iOS/Android menu labels, fact-check hardware/OS limitations, and write the 5-beat 35–55s script + NotebookLM prompts + caption pack.
   - Follow `phone-ui-simulator` to populate the `scenes` array for Mode B rendering.

3. **Execute chosen production mode**:
   - **Mode A Automated (NotebookLM via `notebooklm-py` + `NOTEBOOKLM_AUTH_JSON`)**:
     ```bash
     python3 -m tiktok_automation.cli notebooklm-auth-check
     python3 -m tiktok_automation.cli build-mode-a --date YYYY-MM-DD --format short --push-drive
     ```
     (Saves resumable state in `_work/notebooklm_state.json`; re-running resumes waiting on the existing `task_id` without creating duplicate videos.)
   - **Mode B (Phone UI Simulator — 100% automated on Cloud, also writes Mode A pack `01`–`05`)**:
     ```bash
     python3 -m tiktok_automation.cli build-mode-b TikTok_Automation/output/YYYY-MM-DD/_work/spec.json --push-drive
     ```
   - **Mode A Manual Drive Fallback (When user returns a `06_Video_NotebookLM.mp4` link from Google Drive)**:
     ```bash
     python3 -m tiktok_automation.cli postprod-notebooklm --drive-url "<drive_url>" --push-drive
     ```

4. **Visual & technical quality gate**:
   - Verify `10_Bao_cao.json` shows `passed: true` (`1080x1920`, `H.264`, `AAC`, `< 60s`, subtitles burned).
   - Visually inspect `07_Video_TikTok.mp4` using `view_file` to confirm Vietnamese spelling, layout framing, readable pill subtitles, and clean female voiceover before handing the Google Drive link to the user.

5. **Deliverables**:
   - Return the Google Drive folder/video URL (`07_Video_TikTok.mp4`), copy-ready `08_Caption.txt` contents, and reminder to enable TikTok's AI-generated content disclosure switch.
