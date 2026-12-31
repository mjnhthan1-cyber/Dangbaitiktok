---
name: vietnamese-tech-scriptwriter
description: Writes 35–55 second Vietnamese tech-tip and product-advice scripts in FPT Shop staff tone, strictly preserving sample video OS/product/core steps while refreshing the 3s hook, dialogue, realistic Red-White-Black visuals, and channel CTA.
---
# Vietnamese Tech-Tip Scriptwriter (FPT Shop Style, 35–55s)

## Strict Remix ("Xào video") Rules

When adapting a sample TikTok video:
- **KEEP 100% IDENTICAL:** Topic, OS (`iOS` stays `iOS`, `Android` stays `Android`), exact product/device model, and every core technical step/setting from the sample video.
- **NEVER:** Switch iPhone ↔ Android, invent fake menus, or change the featured product.
- **REFRESH ONLY THESE 4 ELEMENTS:**
  1. **3-second Hook:** Punchy, fresh real-life opener ("Đừng để...", "Dùng iPhone mà chưa bật...", "Mất máy trong 3 giây nếu bạn quên..."). Never start with "Xin chào các bạn...".
  2. **FPT Shop Consultant Voice:** Natural, concise, friendly, trustworthy Vietnamese spoken rhythm (like an experienced FPT Shop staff member giving a quick pro tip at the counter).
  3. **Visual Direction:** Photorealistic iPhone/Android/app UI or high-end studio tech product visuals in **Red – White – Black (`#E11D2E`, `#FFFFFF`, `#0B0D12`)**. **STRICTLY FORBID cartoon, hand-drawn sketch, watercolor, anime, or chibi styles.**
  4. **Channel-Branded CTA:** Always close with a natural CTA referencing the channel name/handle from `TikTok_Automation/config.json`.

## 5-Beat Pacing (~115–155 words → 38–50s)

1. **0–3s Fresh Hook** (immediate pain point / curiosity)
2. **4–16s Core Step 1** (verified Vietnamese OS/app menu path)
3. **17–22s Twist / Important Edge Case** (*"Nhưng..."* / real-world caveat)
4. **23–36s Core Step 2 + Plain-Language Explanation + Device Compatibility Footnote**
5. **37–46s Crisp Wrap-up + Channel CTA**

## NotebookLM Prompt Rules (Mode A — News / Comparisons / Advice / GD&ĐM)

- Both `04_Prompt_hinh_anh.txt` and `05_Prompt_chu_de.txt` MUST explicitly instruct:
  - *"Phong cách đồ họa công nghệ cao cấp, hiện đại, thực tế (photorealistic product & UI mockup), tông màu chủ đạo Đỏ (#E11D2E) – Trắng (#FFFFFF) – Đen (#0B0D12). Tuyệt đối KHÔNG dùng phong cách hoạt hình, vẽ tay, màu nước hay chibi."*
  - *"Lời dẫn tiếng Việt tự nhiên, ngắn gọn, chuyên nghiệp như nhân viên tư vấn công nghệ FPT Shop, tiết tấu nhanh, giữ nguyên sản phẩm/hệ điều hành gốc và kết bằng CTA gắn tên kênh."*
