# Hướng Dẫn Cài 1 Lần Trên Máy Tính Việt Nam (Antigravity Desktop)

Chạy trực tiếp trên máy tính của bạn tại Việt Nam giúp đọc thẳng **100% link TikTok Việt Nam** (không bị lỗi khóa vùng `10231` từ máy chủ Mỹ) — sau khi cài 1 lần, mỗi ngày bạn **chỉ cần dán link TikTok vào chat và không cần thao tác tay gì thêm**.

## Bước 1 — Tải dự án về máy (chỉ làm 1 lần)
Mở **Windows PowerShell** và chạy:
```powershell
git clone https://github.com/mjnhthan1-cyber/Dangbaitiktok.git
cd Dangbaitiktok
```

## Bước 2 — Chạy lệnh cài tự động (chỉ làm 1 lần)
```powershell
powershell -ExecutionPolicy Bypass -File .\setup_windows.ps1
```
Script sẽ tự động:
- Kiểm tra/cài `FFmpeg`.
- Cài `yt-dlp` (kèm `curl-cffi`), `faster-whisper`, `notebooklm-py`, `playwright` + Chromium, `pillow`, `edge-tts`.
- Chạy kiểm thử toàn bộ 16 test tự động.

## Bước 3 — Đăng nhập NotebookLM (chỉ làm 1 lần)
```powershell
.\.venv\Scripts\notebooklm.exe login
```
*(Trình duyệt mở ra → bạn đăng nhập tài khoản Google NotebookLM 1 lần là máy tự lưu phiên lâu dài).*

## Bước 4 — Sử dụng hàng ngày (0 thao tác tay)
1. Mở **Antigravity Desktop** → chọn **Open Folder** → mở thư mục `Dangbaitiktok` vừa tải.
2. Dán trực tiếp bất kỳ link TikTok nào (kể cả link rút gọn `vt.tiktok.com` hay các kênh `@tombietne`, `@mrcaumobile`).
3. Hệ thống tự động chạy trọn vòng:
   `Tải & bóc tách video mẫu → Tạo thumbnail 9:16 → Kiểm tra Pre-Render Validator → Lấy giọng đọc NotebookLM (sổ tháng) → Dựng Full Hybrid Kiểu A + Karaoke + UI SFX + -14 LUFS + Watermark @bambuamahay → AI Agent Kiểm Duyệt PASS 100% → Lưu sẵn file MP4 + Thumbnail + Caption tại TikTok_Automation\output\YYYY-MM-DD\` (mở thẳng trong File Explorer của bạn để đăng TikTok!).
