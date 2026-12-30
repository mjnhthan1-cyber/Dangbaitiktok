---
name: phone-ui-simulator
description: Builds Mode B storyboard JSON specs and renders crisp 1080x1920 30fps iOS/Android Vietnamese Settings UI videos with orange highlight boxes, smooth toggle switches, procedural SFX, and female Vietnamese TTS. Use when producing Mode B videos without waiting on NotebookLM.
---
# Phone UI Simulator (Mode B)

Use `tiktok_automation/phone_simulator.py` + `tiktok_automation/tts_sfx.py` via `python3 -m tiktok_automation.cli build-mode-b <spec.json>`.

## Supported Scene Types (`spec["scenes"][i]["type"]`)

1. **`quick_settings`**: Dark lock-screen quick settings tile grid (`tiles`: `[{icon, label, state: "orange"|"blue"|"locked"|""}]`, `highlight_index`, `banner_title`, `banner_body`, `banner_ok`). Ideal for hooks and post-lock confirmation.
2. **`settings_list`**: Authentic light-mode iOS or Android Settings list (`header`, `section_label`, `show_back`, `rows`: `[{icon, color, title, desc, kind: "nav"|"toggle", from_on, to_on, value}]`, `highlight_index`). Smoothly animates entrance, glowing orange border (`#FF7A1A`), tap ripple, and toggle switch transition.
3. **`power_twist`**: PIN lock screen with animated concentric orange pulse rings over the physical side volume/power buttons (`prompt_title`, `banner_title`, `banner_body`).
4. **`radar_map`**: Dark map grid with expanding cyan radar waves and pulsing pin (`card_title`, `card_desc`). Ideal for explaining offline tracking / wireless mechanics.
5. **`summary_cta`**: Clean green-accented recap checklist (`heading`, `items`: list of strings, `cta_text`).

## Scene Design Rules

- Set `platform` to `"ios"` (Dynamic Island, green toggles) or `"android"` (punch-hole camera, blue One UI toggles).
- Keep `mood` as `""` (studio slate), `"danger"` (warm red/amber for threat/twist scenes), or `"success"` (teal/green for resolution/CTA).
- Use `sfx`: `"alert"`, `"tap"`, `"toggle"`, `"radar"`, or `"success"` matched to the scene action.
- Add `footnote` on technical-limit scenes (rendered cleanly in a dark rounded disclaimer bar at the bottom).
- Keep the top `22%` of the frame clear — reserved for `tiktok-postprod-subtitles` pill captions.
