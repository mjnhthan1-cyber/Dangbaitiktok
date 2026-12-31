# DANH SÁCH NÂNG CẤP ĐÃ CHỐT (CHỜ TRIỂN KHAI)

> Ghi nhận theo yêu cầu của chủ kênh `Bấm Bừa Mà Hay` (`@bambuamahay`) ngày `2026-12-31`.
> Trạng thái: **Đã lưu ý tưởng — Chưa code triển khai** (chờ chốt thêm các nâng cấp khác rồi triển khai đồng bộ).

## Các hạng mục đã chọn áp dụng

1. **Hạng mục #1 — Lớp âm thanh thao tác UI (`UI SFX` khớp từng hành động `at`):**
   - Trộn thêm SFX tinh tế (`-18dB` đến `-14dB`, không lấn giọng đọc NotebookLM): tiếng chạm (`tap`), tiếng gạt công tắc iOS/Android (`toggle click`), tiếng trượt trang (`whoosh`) đúng tại từng mốc `at` của `actions` trong bản Hybrid V4.

2. **Hạng mục #2 — Nâng cấp 3 giây Hook mở đầu bằng ảnh 3D/Studio có chuyển động Zoom:**
   - Thay màn hình khóa tĩnh ở Cảnh 01 (Hook 3–5 giây đầu) bằng ảnh công nghệ Đỏ–Trắng–Đen cực bắt mắt (do AI Visual Agent tạo hoặc tận dụng layout `thumbnail.jpg`) chạy hiệu ứng zoom-in mượt + chữ tiêu đề cảnh báo nổi bật, sau đó trượt mượt vào màn hình Cài đặt điện thoại thật.

3. **Hạng mục #4 — Quy trình gửi dồn link vào Hàng đợi (`queue`) & lịch tự động (`/schedule`):**
   - Hỗ trợ gửi dồn nhiều link TikTok mẫu một lúc vào hàng đợi, tự động sản xuất tối đa 1 video/ngày (đủ MP4 + Thumbnail + Caption trên Google Drive), sẵn sàng kết hợp `/schedule` khi chủ kênh muốn chạy tự động theo khung giờ cố định.
