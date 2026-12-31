---
name: tiktok-tip-pipeline
description: Orchestrates the end-to-end daily TikTok short-video workflow (<60s Vietnamese tech/FPT Shop videos) with strict sample remix preservation, automatic topic-based routing (Mode B Realistic Phone UI for phone/app tips vs Mode A NotebookLM for news/comparisons/advice/GD&ĐM), Red-White-Black premium tech branding, and Google Drive delivery.
---
# TikTok Tip Pipeline (FPT Shop Rules — Mode A + Mode B)

Produce 1 verified, ready-to-upload Vietnamese TikTok video (< 60s) per day. Never auto-publish to TikTok Studio; always stop at delivering the verified `07_Video_TikTok.mp4` + `08_Caption.txt` via Google Drive for manual upload.

## Non-Negotiable Rules

1. **Strict Remix Fidelity ("Xào video" từ link TikTok mẫu):**
   - **Preserve 100% of the sample video's topic, operating system (`iOS` stays `iOS`, `Android` stays `Android`), product model, and core step-by-step instructions.** NEVER swap iOS ↔ Android or change the product line.
   - **Refresh ONLY:**
     - The opening 3-second hook
     - Natural, concise narration in the **FPT Shop tech consultant voice** (female voice `vi-VN-HoaiMyNeural`)
     - More realistic visual illustrations (Red–White–Black premium tech theme; ZERO cartoon/hand-drawn/chibi)
     - Channel-branded CTA read from `TikTok_Automation/config.json`

2. **Automatic Topic-Based Routing:**
   - **Phone / App how-to tips (Mẹo thao tác điện thoại/ứng dụng):** Route to **Mode B (`build-mode-b`)** — realistic iOS/Android UI simulator, 100% automated, clean of third-party outro logos.
   - **Tech news, comparisons, buying advice, Home Appliances / GD&ĐM (Tin tức, so sánh, tư vấn, GD&ĐM):** Route to **Mode A (`build-mode-a`)** — automated Google NotebookLM with explicit prompts forcing **photorealistic Red–White–Black premium tech visuals (NO cartoon, NO hand-drawn sketch, NO chibi)**, plus automatic FFmpeg trimming of the trailing NotebookLM outro card (if auto-trim cannot cleanly detect the outro, flag it in `10_Bao_cao.json` so the user can trim manually).

3. **Input Intake:**
   - Always accept direct **TikTok sample links** via `intake`:
     ```bash
     python3 -m tiktok_automation.cli intake "<tiktok_url_or_source>"
     ```
   - If the Cloud VM hits a TikTok region block / login wall, notify the user clearly without inventing content and ask for a Google Drive video link or transcript.

## Execution Steps

1. Run `intake` to verify quota (max 1 video/day), deduplication, and source access.
2. Draft the full spec JSON following `vietnamese-tech-scriptwriter` (strict remix fidelity + FPT Shop consultant tone + channel CTA from `config.json`) and `phone-ui-simulator` (if Mode B).
3. Run the routed pipeline:
   - **Mode B (Phone/App UI tips):**
     ```bash
     python3 -m tiktok_automation.cli build-mode-b TikTok_Automation/output/YYYY-MM-DD/_work/spec.json --push-drive
     ```
   - **Mode A (News / Comparisons / Advice / GD&ĐM):**
     ```bash
     python3 -m tiktok_automation.cli notebooklm-auth-check
     python3 -m tiktok_automation.cli build-mode-a --spec TikTok_Automation/output/YYYY-MM-DD/_work/spec.json --format short --push-drive
     ```
4. Inspect `10_Bao_cao.json` (`passed: true`, check `outro_trim.outro_trimmed` for Mode A) and watch `07_Video_TikTok.mp4` via `view_file` before sending the Google Drive link and `08_Caption.txt` to the user.
