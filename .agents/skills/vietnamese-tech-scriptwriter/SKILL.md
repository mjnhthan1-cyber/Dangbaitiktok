---
name: vietnamese-tech-scriptwriter
description: Writes high-retention 35–55 second Vietnamese iPhone/Android tech-tip scripts modeled after @tombietne's 5-beat structure, verified Vietnamese OS menu names, NotebookLM Short/Explainer prompts, and TikTok caption packs. Use when drafting 01..05, 08, and 09 deliverables.
---
# Vietnamese Tech-Tip Scriptwriter (35–55s)

## 5-Beat Formula (Zero Fluff)

1. **Beat 1 — Hook tình huống (0–6s):** Open immediately with a vivid real-world risk or pain point ("Ai đó giật điện thoại của bạn...", "Pin tụt không phanh chỉ vì một công tắc..."). Never start with "Xin chào các bạn hôm nay mình sẽ...".
2. **Beat 2 — Giải pháp 1 (7–17s):** Give exact verified Vietnamese menu path (`Cài đặt → ... → bật/tắt ...`) and immediately state the direct benefit.
3. **Beat 3 — Cú ngoặt / Lỗ hổng (18–22s):** Introduce a surprising twist starting with *"Nhưng..."* (e.g., hard reboot, hidden setting, common mistake) to lock viewer retention past the midpoint.
4. **Beat 4 — Giải pháp 2 + Cơ chế + Chú thích kỹ thuật (23–36s):** Give the second crucial setting, explain *how it works* in one vivid plain-Vietnamese sentence, and include a concise `footnote` stating OS/device compatibility limits.
5. **Beat 5 — Kết gọn + CTA chia sẻ tự nhiên (37–46s):** 1-sentence wrap-up + natural share trigger ("Gửi ngay cho người hay dùng [iPhone/Samsung] nha!").

## Verification & Originality Rules

- **Verify exact Vietnamese OS labels** (via web search / official Apple, Samsung, Google docs) before writing — never invent menu names.
- **No plagiarism:** Rewrite structure, angle, and examples completely; save real reference URLs to `09_Nguon_tham_khao.txt`.
- **Target length:** ~115–155 Vietnamese words total so female `edge-tts` (`+8%` rate) finishes comfortably in **38–50 seconds**.
- **NotebookLM Prompts:**
  - `04_Prompt_hinh_anh.txt`: For `Explainer` (16:9) custom visual style — high-contrast modern tech cards, large legible Vietnamese text, clean center composition safe for 9:16 framing.
  - `05_Prompt_chu_de.txt`: For `Short` (9:16, ~60s, Vietnamese) steering prompt — emphasize fast pacing, 5-beat flow, zero filler, natural Vietnamese narration, and closing CTA.
- **Caption Pack (`08_Caption.txt`):** Short title, engaging caption, 3–5 relevant niche hashtags only, comment-prompting question, cover title, and AI content disclosure reminder.
