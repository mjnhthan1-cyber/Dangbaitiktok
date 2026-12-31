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
3. `hook_visual` — 3–5s animated Ken Burns zoom-in 3D/Studio image hook (`image_path` + Red–White–Black alert headline card)
4. `split_compare` — 2-card visual comparison (`bad_title`/`bad_points` red `✗` vs `good_title`/`good_points` green `✓`)
5. `power_twist` — PIN lock pad + pulsing red side-button rings
6. `radar_map` — Dark studio map grid with expanding red radar waves & location pin
7. `summary_cta` — Dark Red–White–Black recap checklist + branded channel CTA pill + avatar
