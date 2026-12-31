---
name: tiktok-tip-pipeline
description: Orchestrates the 100% NotebookLM daily TikTok short-video workflow (<60s) for personal tech channel Bấm Bừa Mà Hay (@bambuamahay), preserving sample video OS/product/steps, enforcing Red-White-Black realistic tech visuals, auto-trimming trailing NotebookLM outro cards via FFmpeg, and delivering final MP4 + caption via Google Drive.
---
# TikTok Tip Pipeline — Bấm Bừa Mà Hay (`@bambuamahay`, 100% NotebookLM)

Produce 1 verified, ready-to-upload Vietnamese TikTok video (< 60s) per day using **Google NotebookLM (`Mode A`)** as the sole default production engine. Never auto-publish to TikTok Studio; always stop at delivering the verified `07_Video_TikTok.mp4` + `08_Caption.txt` via Google Drive for manual upload.

## Non-Negotiable Rules

1. **Personal Brand Identity (`Bấm Bừa Mà Hay` / `@bambuamahay`):**
   - This is a **personal tech creator channel** — NOT a retail store/brand account (never mention FPT Shop or use sales/store-staff phrasing).
   - Tone: Friendly, witty, crisp, real-world friend sharing genuinely useful phone tips (*"Bấm thì bừa, mẹo thì chuẩn!"*).
   - Fixed closing CTA: **`"Theo dõi Bấm Bừa Mà Hay để mai bấm tiếp nhé!"`**

2. **Strict Remix Fidelity ("Xào video" từ link TikTok mẫu):**
   - **Preserve 100% of the sample video's topic, OS (`iOS` stays `iOS`, `Android` stays `Android`), product model, and core steps.** NEVER swap iOS ↔ Android or change the product line.
   - **Refresh ONLY:** 3-second hook, natural dialogue in `Bấm Bừa Mà Hay` personal style, realistic Red–White–Black tech visuals, and the fixed channel CTA.

3. **100% NotebookLM Production (1 Notebook / Month) + Auto Outro Trim:**
   - **Notebook Organization:** Reuse **1 single Notebook per month** named `Bấm Bừa Mà Hay - YYYY-MM` (cached in `config.json -> notebooklm.monthly_notebooks`). Merge `01 + 02 + 03` into **1 date-prefixed source file per video** (~30 sources/month, safely under the 50-source free cap) and ALWAYS pass `-s <source_id>` so NotebookLM strictly reads only today's source without mixing older videos.
   - Always generate via automated NotebookLM (`notebooklm-py` with durable `NOTEBOOKLM_MASTER_TOKEN_JSON` auto-refresh):
     - Default format: **`short`** (`9:16`, `<60s`, Vietnamese) with explicit Red–White–Black realistic tech directives in `05_Prompt_chu_de.txt` (NO cartoon, NO hand-drawn sketch, NO chibi).
     - Automatically trim trailing light or dark `Gemini Notebook` outro cards via FFmpeg (`detect_and_trim_notebooklm_outro`), normalize to `1080×1920` `30fps` `H.264/AAC`, and skip duplicate pill captions on `short` (since `Short` already embeds synced Vietnamese captions).
     - If `outro_trimmed` is `false`, clearly inform the user to trim the outro manually before posting.
   - Keep Mode B (`build-mode-b`) only if the user explicitly requests it.

## Execution Steps

1. **Intake & Quota Check (Direct TikTok link):**
   ```bash
   python3 -m tiktok_automation.cli intake "<tiktok_url_or_source>"
   ```
   - Download & watch the sample video directly via `yt-dlp` + `view_file` so zero details are guessed. If region-blocked on Cloud, ask for Google Drive video or transcript.
2. **Draft deliverables `01`–`05`, `08`, `09`** following `vietnamese-tech-scriptwriter`.
3. **Run automated NotebookLM pipeline (resumable via `_work/notebooklm_state.json`):**
   ```bash
   python3 -m tiktok_automation.cli notebooklm-auth-check
   python3 -m tiktok_automation.cli build-mode-a --spec TikTok_Automation/output/YYYY-MM-DD/_work/spec.json --format short --no-wait
   ```
   Wait/poll in safe 500s windows until downloaded, then run postprod (`trim_outro=True`, `1080×1920`) and upload to Google Drive (`TikTok_Automation/YYYY-MM-DD`).
4. **Visual QA Gate:** Watch `07_Video_TikTok.mp4` via `view_file` to verify zero typos, clean outro trim, Red–White–Black tech visuals, accurate OS/steps, and exact closing CTA before handing over the Drive link and `08_Caption.txt`.
