---
name: tiktok-tip-pipeline
description: Orchestrates the daily TikTok short-video workflow (<60s) for personal tech channel Bấm Bừa Mà Hay (@bambuamahay), automatically routing Settings/App step-by-step UI tutorials to 1:1 synced Phone UI Simulator (Mode B) and conceptual/comparison videos to NotebookLM (Mode A), enforcing Red-White-Black realistic tech visuals, running a mandatory closed-loop AI QA Auditor with persistent lessons learned, and delivering verified MP4 + thumbnail + caption via Google Drive.
---
# TikTok Tip Pipeline — Bấm Bừa Mà Hay (`@bambuamahay`)

Produce 1 verified, ready-to-upload Vietnamese TikTok video (< 60s) per day. Never auto-publish to TikTok Studio; always stop at delivering the QA-PASSED `07_Video_TikTok.mp4` + `thumbnail.jpg` + `08_Caption.txt` via Google Drive for manual upload.

## Non-Negotiable Rules

1. **Read Past QA Lessons FIRST (Closed-Loop Learning):**
   - Before writing scripts or rendering ANY video, ALWAYS run:
     ```bash
     python3 -m tiktok_automation.cli qa-lessons
     ```
   - Obey every active rule in `TikTok_Automation/qa_lessons.json` / `qa_lessons.md` so past defects never recur.

2. **Personal Brand Identity (`Bấm Bừa Mà Hay` / `@bambuamahay`):**
   - Personal tech creator channel — NOT a retail store/brand account (never mention FPT Shop or sales phrasing).
   - Tone: Friendly, witty, crisp, real-world friend sharing genuinely useful phone tips (*"Bấm thì bừa, mẹo thì chuẩn!"*).
   - Fixed closing CTA: **`"Theo dõi Bấm Bừa Mà Hay để mai bấm tiếp nhé!"`**

3. **Strict Remix Fidelity ("Xào video" từ link TikTok mẫu):**
   - **Preserve 100% of the sample video's topic, OS (`iOS` stays `iOS`, `Android` stays `Android`), product model, and core steps.** NEVER swap iOS ↔ Android or change the product line.
   - **Refresh ONLY:** 3-second hook, natural dialogue in `Bấm Bừa Mà Hay` personal style, realistic Red–White–Black tech visuals, and the fixed channel CTA.

4. **Smart Engine Routing (Enforced by Lesson `L001` + Hướng A Hybrid):**
   - **Settings / App Step-by-Step UI Tutorials** (videos where voice walks through exact phone menus like *Cài đặt → Cài đặt chung → Giới thiệu → Khóa mạng*):
     - **MUST use Hướng A — Hybrid (`hybrid_composer.py`):** Generate `06_Video_NotebookLM.mp4` in the monthly notebook `Bấm Bừa Mà Hay - YYYY-MM` to get NotebookLM's natural Vietnamese voice + BGM → auto-trim trailing outro → extract word-level timestamps with `faster-whisper` → sync **1 tap = 1 dedicated Vietnamese screen** via `phone_simulator.py` + burn typo-free Vietnamese pill subtitles using `reference_script`.
     - Fallback to pure Mode B (`build-mode-b`) only if NotebookLM is unavailable.
   - **Conceptual / Physical / Comparison / Tech News Tips** (e.g., tapping screen to hear sound, battery science, news):
     - **Use Mode A (`build-mode-a` / Google NotebookLM `short`)** inside the single monthly notebook `Bấm Bừa Mà Hay - YYYY-MM` (1 merged date-prefixed source per video, `-s <source_id>` isolation, auto-trim trailing light/dark outro via FFmpeg).

5. **Mandatory AI QA Auditor Gate (`video-qa-auditor`) — Zero Exceptions:**
   - NEVER upload to Google Drive or deliver to the user until an independent AI QA Auditor (`video-qa-auditor` subagent / skill) runs:
     1. `python3 -m tiktok_automation.cli qa-prepare --date YYYY-MM-DD --attempt <N>`
     2. Frame-by-frame inspection of `contact_sheet.jpg` against every Whisper voice segment in `audit_manifest.json`.
     3. `python3 -m tiktok_automation.cli qa-record ...`
   - If `FAIL`: log `root_cause`, `action_taken`, and `preventive_rule` to `qa_lessons.json`, apply concrete fixes, re-render, and re-audit (up to 3 attempts) until **100% PASS**.

## Execution Steps

1. **Load Lessons + Intake:**
   ```bash
   python3 -m tiktok_automation.cli qa-lessons
   python3 -m tiktok_automation.cli intake "<tiktok_url_or_source>"
   ```
   Download & inspect sample video (`yt-dlp` + `view_file`) so zero details are guessed.
2. **Draft deliverables `01`–`05`, `08`, `09` + `_work/spec.json`** (for Mode B, split every single menu tap into its own scene so Voice ↔ Screen sync is 1:1).
3. **Render video** via `build-mode-b` (UI-step tutorials) or `build-mode-a` (conceptual/comparison tips), and generate matching `9:16` Red–White–Black `thumbnail.jpg`.
4. **Mandatory AI QA Audit Loop (`video-qa-auditor`):** Run `qa-prepare` → inspect every frame vs voice → `qa-record`. If `FAIL`, fix + log lesson + rebuild. Only when `PASS`, upload to Google Drive (`TikTok_Automation/YYYY-MM-DD`), bookmark `.url.json`, commit/push text deliverables + `qa_lessons.*` + `11_QA_Report.json` to GitHub, and deliver concise caption + hashtags.
