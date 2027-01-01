---
name: phone-ui-simulator
description: Builds Mode B storyboard JSON specs and renders realistic 1080x1920 30fps iOS/Android Vietnamese Settings UI videos in the Red-White-Black premium tech theme with red highlight boxes, authentic OS toggles, procedural SFX, and female Vietnamese TTS.
---
# Phone UI Simulator (Mode B — Preferred for Phone & App Tips)

Default production engine for **all phone & mobile app tutorial videos** because it renders crisp, accurate, logo-free real iOS/Android UI screens automatically.

## Visual Standards

- **Theme:** Premium Red – White – Black studio palette (`#E11D2E` primary red, `#FF4D57` accent red, `#FFFFFF` crisp white, `#0B0D12` obsidian black). Zero cartoon, sketch, or chibi elements.
- **OS Fidelity (Strict):**
  - If the sample video is **iPhone / iOS** → MUST set `"platform": "ios"` (Dynamic Island, authentic iOS light settings cards, green `#22c55e` switches, exact Vietnamese iOS labels).
  - If the sample video is **Android / Samsung / Xiaomi** → MUST set `"platform": "android"` (punch-hole camera, authentic One UI / Android labels, blue `#2563eb` switches).
- **Highlight & Focus:** Glowing tech-red (`#E11D2E`) highlight box + tap ripple around each tapped menu row or switch.
- **Top Safe Zone:** Top `22%` reserved cleanly for obsidian-and-red pill subtitles (`position_y_ratio: 0.095`).

## Supported Scene Types (`spec["scenes"][i]["type"]`)

1. `quick_settings` — Dark lock-screen quick settings / Control Center grid + red warning banner
2. `settings_list` — Authentic light-mode iOS/Android Settings screen supporting **Kiểu A Live Micro-Interactions** (`actions` array synced to exact Whisper word timestamps):
   - `{"at": <sec>, "type": "circle", "row": <idx>}` — Animated red SVG stroke draws around the exact row when spoken.
   - `{"at": <sec>, "type": "tap", "row": <idx>}` — Glowing red touch dot + expanding ripple + physical row press-down.
   - `{"at": <sec>, "type": "toggle", "row": <idx>, "from": false, "to": true}` — Touch dot taps the switch and smoothly slides it OFF↔ON (or ON↔OFF) with authentic OS color transition.
   - `{"at": <sec>, "type": "scroll_to", "offset": <px>}` — Smoothly scrolls the list down when narration says *"kéo xuống..."*.
   - `{"at": <sec>, "type": "spotlight", "row": <idx>}` — Gently dims non-target rows and elevates/focuses the key target row.
   - `"transition": "push" | "pop" | "fade"` — Authentic horizontal iOS/Android slide-in/slide-back page transition.
3. `full_broll` — Full-bleed `1080×1920` photorealistic 9:16 illustration with smooth Ken Burns pan/zoom, top/bottom dark vignette, bottom caption pill (`caption_tag`), and safe-zone `@bambuamahay` watermark (NO phone chassis). Use for real-world dramatic hooks/situations (e.g. street iPhone snatch, offline Find My signal waves, reporting GPS location to police).
4. `icloud_find_ui` — Authentic Safari `icloud.com/find` web app UI with dark radar map, pulsing device GPS pin, interactive green transition on **`Đánh dấu là bị mất`** (`mark_lost_at`), and giant animated red `✕` + **`CẤM BẤM!`** badge crossing out **`Xóa khỏi tài khoản`** (`forbid_erase_at`).
5. `faceid_blocked_ui` — Authentic Apple Account `Đăng nhập & Bảo mật` screen overlaid with an animated red iOS modal **`Không khớp khuôn mặt ✕ — ĐÃ CHẶN KẺ GIAN ✓`** proving Stolen Device Protection blocks passcode-only password changes.
6. `hook_visual` — 2–4s animated Ken Burns safe-zoom (`0.98→1.03`, `object-fit: contain`) 3D/Studio image hook (`image_path` + optional Red–White–Black alert card).
7. `split_compare` — 2-card visual comparison (`bad_title`/`bad_points` red `✗` vs `good_title`/`good_points` green `✓`); use ONLY for genuine side-by-side comparisons (never as a lazy bullet-point substitute for real-world actions or web UIs per Lesson `L003`).
8. `power_twist` — PIN lock pad + pulsing red side-button rings.
9. `radar_map` — Dark studio map grid with expanding red radar waves & location pin.
10. `summary_cta` — Dark Red–White–Black recap checklist + branded channel CTA pill + avatar.

## Pacing & Visual Richness Rule (Lesson `L003`)

- **Never hold a static frame > 4 seconds** without a scene cut, B-roll change, or Kiểu A micro-interaction (`circle` / `tap` / `toggle` / `scroll_to`).
- Match **every spoken story beat** with a dedicated visual: real-world incidents → `full_broll` (generated 9:16 photorealistic image, zero text/cartoon); website/app actions → realistic browser/app UI (`icloud_find_ui`, `faceid_blocked_ui`, `quick_settings`, `settings_list`).

## Autonomous Peer-to-Peer Loop with `video-qa-auditor`

When invoked as a dedicated `phone-ui-simulator` subagent paired with `video-qa-auditor`:
1. Always run `python3 -m tiktok_automation.cli qa-lessons` before editing or rendering so every active lesson (`L001`, `L002`, `L003`, ...) is obeyed.
2. When `video-qa-auditor` sends a direct `FAIL` fix order via `send_message`:
   - Apply exact timing (`scene_windows`, `actions[].at`, `mark_lost_at`, `forbid_erase_at`) and UI/CSS fixes in `_work/spec.json` and/or `tiktok_automation/phone_simulator.py`.
   - Validate with `python3 -m tiktok_automation.cli validate-spec <spec.json>` (must be 0 errors).
   - Re-render `07_Video_TikTok.mp4` via `hybrid_composer.py` (preserving NotebookLM voice/BGM, UI SFX, `-14 LUFS`, Karaoke subtitles, `@bambuamahay` watermark).
   - Run `python3 -m tiktok_automation.cli qa-prepare --date <YYYY-MM-DD> --attempt <N+1>` and message `video-qa-auditor` directly via `send_message` to re-audit automatically until **100% PASS** (max 3 attempts).
3. **Zero-Stall Handoff Rule (`L005` — Cấm ngủ quên / rớt bàn giao):**
   - NEVER go `idle` after merely *writing text* claiming you handed off — you MUST invoke the `send_message` tool to `video-qa-auditor`'s exact `conversationId`, confirm `"Message sent to ..."`, AND send a 1-line handoff status notice to Coordinator so the pipeline never stalls silently.



