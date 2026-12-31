# Dangbaitiktok — TikTok Automation cho kênh Bấm Bừa Mà Hay (`@bambuamahay`)

> *"Bấm thì bừa, mẹo thì chuẩn!"* — Kênh thương hiệu cá nhân chia sẻ mẹo điện thoại & công nghệ ngắn gọn dưới 60 giây.

Quy trình tự động hóa sản xuất video ngắn TikTok (**100% sử dụng Google NotebookLM mặc định**, xác thực 1 lần bền vững bằng Master Token) theo phong cách công nghệ cao cấp (**tông Đỏ – Trắng – Đen**, không hoạt hình/vẽ tay/chibi), áp dụng quy tắc **"Xào video" chuẩn gốc** (giữ 100% chủ đề, hệ điều hành iOS/Android, sản phẩm và các bước cốt lõi; chỉ làm mới 3s hook, lời thoại gần gũi mang cá tính riêng của `Bấm Bừa Mà Hay`, hình ảnh công nghệ Đỏ – Trắng – Đen và câu kết *"Theo dõi Bấm Bừa Mà Hay để mai bấm tiếp nhé!"*).

## Luồng vận hành chuẩn

- **Đầu vào:** Nạp trực tiếp từ link TikTok mẫu (tải & phân tích trực tiếp bằng `yt-dlp`; fallback Google Drive/transcript nếu bị chặn khu vực).
- **Sản xuất 100% bằng NotebookLM (`build-mode-a`):** Tự động làm mới phiên bằng `NOTEBOOKLM_MASTER_TOKEN_JSON` → tạo sổ → nạp 3 tài liệu `01`, `02`, `03` → dựng **Video Overview (`Short` 9:16 tiếng Việt)** ép phong cách công nghệ Đỏ – Trắng – Đen → tải `06_Video_NotebookLM.mp4` → **tự động cắt outro/logo cuối video bằng FFmpeg** (hỗ trợ cả nền sáng lẫn nền tối) → chuẩn hóa `1080×1920` (`H.264/AAC`) → đẩy `07_Video_TikTok.mp4` + `08_Caption.txt` lên Google Drive để bạn tải về đăng thủ công.
- *(Chế độ B mô phỏng giao diện UI vẫn được giữ dự phòng trong mã nguồn khi cần gọi riêng.)*

## Cấu trúc thư mục

```text
Dangbaitiktok/
├── .agents/
│   ├── environment.json
│   └── skills/
│       ├── tiktok-tip-pipeline/SKILL.md
│       ├── vietnamese-tech-scriptwriter/SKILL.md
│       ├── phone-ui-simulator/SKILL.md
│       └── tiktok-postprod-subtitles/SKILL.md
├── tiktok_automation/
│   ├── cli.py
│   ├── config.py
│   ├── history.py
│   ├── ingest.py
│   ├── content_pack.py
│   ├── tts_sfx.py
│   ├── phone_simulator.py
│   ├── postprod.py
│   └── drive_sync.py
├── TikTok_Automation/
│   ├── config.json
│   ├── input/queue.json
│   ├── history/processed.json
│   └── output/YYYY-MM-DD/
│       ├── 01_Noi_dung_chuyen_sau.txt
│       ├── 02_Kich_ban_video.txt
│       ├── 03_Storyboard.txt
│       ├── 04_Prompt_hinh_anh.txt
│       ├── 05_Prompt_chu_de.txt
│       ├── 06_Video_NotebookLM.mp4   (lưu cục bộ / Google Drive)
│       ├── 07_Video_TikTok.mp4       (lưu cục bộ / Google Drive)
│       ├── 08_Caption.txt
│       ├── 09_Nguon_tham_khao.txt
│       └── 10_Bao_cao.json
└── tests/test_pipeline.py
```

## Lệnh sử dụng nhanh

```bash
# Xem trạng thái hạn mức 1 video/ngày, hàng đợi và lịch sử
python3 -m tiktok_automation.cli status

# Tiếp nhận và kiểm tra link YouTube / TikTok / Drive hoặc chủ đề
python3 -m tiktok_automation.cli intake "<URL hoặc chủ đề>"

# Kiểm tra phiên đăng nhập NotebookLM (NOTEBOOKLM_AUTH_JSON / storage_state.json)
python3 -m tiktok_automation.cli notebooklm-auth-check

# Chạy Chế độ A tự động (tạo notebook -> nạp 01..03 -> Video Overview Short tiếng Việt -> tải MP4 -> hậu kỳ phụ đề -> đẩy Drive)
python3 -m tiktok_automation.cli build-mode-a --date 2026-12-30 --format short --push-drive

# Chạy Chế độ B (tạo đủ bộ 01..10 + video mô phỏng điện thoại 1080x1920 + đẩy Google Drive)
python3 -m tiktok_automation.cli build-mode-b path/to/spec.json --push-drive

# Chạy Chế độ A thủ công Pha 2 (hậu kỳ video tải từ NotebookLM trên Google Drive)
python3 -m tiktok_automation.cli postprod-notebooklm --drive-url "<Drive URL>" --push-drive

# Chạy unit tests
pytest -q
```
