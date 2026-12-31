# DANH SÁCH NÂNG CẤP DỰ ÁN `@bambuamahay`

## Đã hoàn thành triển khai (Sẵn sàng từ video `2027-01-03`)
- [x] **Tính năng A — Skill `viral-video-decomposer`**: Bóc tách cấu trúc Hook 3s, nhịp cắt cảnh, điểm cao trào và câu kéo bình luận từ video mẫu trước khi viết kịch bản.
- [x] **Tính năng B — `Pre-Render Validator` (`validator.py` + `validate-spec`)**: Kiểm tra tên thương hiệu cá nhân, câu CTA cố định, hệ điều hành và giới hạn `actions` trước khi render.
- [x] **Tính năng C — Phụ đề Karaoke Highlight từng từ đang đọc (`postprod.py`)**: Bật khung đỏ `#E11D2E` chữ trắng theo đúng từng từ giọng NotebookLM đang phát âm.
- [x] **Tính năng D — Watermark thương hiệu mờ `@bambuamahay` (`phone_simulator.py`)**: Đặt tại góc trên phải (vùng an toàn TikTok).
- [x] **Hạng mục #1 — Lớp âm thanh UI SFX (`tap`, `toggle`, `whoosh`) + Chuẩn hóa âm lượng `-14 LUFS`** (`tts_sfx.py` + `hybrid_composer.py`).
- [x] **Hạng mục #2 — Cảnh mở đầu 3s Hook chuyển động Zoom (`hook_visual`)** (`phone_simulator.py`).
- [x] **Mở rộng Component Library — Cảnh so sánh trực quan (`split_compare`)** (`phone_simulator.py`).
- [x] **Hạng mục #4 — Nạp dồn nhiều link vào hàng đợi (`queue add-batch`)** (`cli.py`).

## Hạng mục dài hạn (Triển khai sau khi đăng 10–15 video thật lên TikTok)
- [ ] **Analytics Feedback Loop**: Ghi nhận lượt xem, tỷ lệ xem hết và bình luận thực tế từ TikTok để AI tự ưu tiên kiểu Hook kéo view tốt nhất cho kênh `@bambuamahay`.
