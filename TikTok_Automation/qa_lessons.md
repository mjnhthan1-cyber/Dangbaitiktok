# SỔ KINH NGHIỆM KIỂM DUYỆT VIDEO (AI QA AUDITOR LESSONS)

> Tự động cập nhật mỗi khi AI Agent Kiểm Duyệt (`video-qa-auditor`) phát hiện lỗi. Mọi video mới BẮT BUỘC đọc các quy tắc phòng ngừa dưới đây trước khi viết kịch bản và dựng hình.

## Quy tắc phòng ngừa đang áp dụng (BẮT BUỘC)

1. Với mọi video mẹo có chuỗi thao tác bấm menu trong Cài đặt/ứng dụng điện thoại: BẮT BUỘC tách 1 bước bấm = 1 cảnh màn hình tiếng Việt thật khớp 1:1 với câu voice bằng Phone UI Simulator (Mode B) thay vì NotebookLM Short trừu tượng; chỉ dùng NotebookLM cho video so sánh/kiến thức/mẹo vật lý không cần nhiều màn hình menu chi tiết.

## Lịch sử lỗi & Thay đổi đã thực hiện

### [L001] Ngày video: `2027-01-02` (Lần 1 — `mode_a_notebooklm_short`)
- **Trạng thái:** `FAIL`
- **Nguyên nhân gốc:** NotebookLM Short sinh ảnh AI trừu tượng, bỏ qua 04_Prompt_hinh_anh.txt, không vẽ được chữ menu tiếng Việt chính xác và không chuyển màn hình theo từng bước bấm; đồng thời 03_Storyboard gộp nhiều bước bấm vào 1 cảnh tĩnh.
- **Thay đổi đã áp dụng để làm lại:** Chuyển video hướng dẫn thao tác menu Cài đặt iOS/Android (2027-01-02) sang Mode B Phone UI Simulator nâng cấp, tách 1 thao tác bấm = 1 cảnh màn hình tiếng Việt thật (Cài đặt -> Cài đặt chung -> Giới thiệu -> Khóa mạng -> Quyền riêng tư & Bảo mật -> Phân tích & Cải tiến -> Dữ liệu phân tích -> panic-full/ResetCounter -> Chuyển hoặc đặt lại iPhone -> Xóa tất cả nội dung và cài đặt -> Màn hình Hello sạch iCloud -> Thẻ kết Bấm Bừa Mà Hay có avatar), đồng bộ 1:1 theo từng câu voice.
- **Kinh nghiệm rút ra (Quy tắc cho lần sau):** Với mọi video mẹo có chuỗi thao tác bấm menu trong Cài đặt/ứng dụng điện thoại: BẮT BUỘC tách 1 bước bấm = 1 cảnh màn hình tiếng Việt thật khớp 1:1 với câu voice bằng Phone UI Simulator (Mode B) thay vì NotebookLM Short trừu tượng; chỉ dùng NotebookLM cho video so sánh/kiến thức/mẹo vật lý không cần nhiều màn hình menu chi tiết.
- **Các mốc lỗi chi tiết:**
  - `09s-11s` | Voice: *Bước 1: vào Cài đặt chung, chọn Giới thiệu, kéo xuống mục Khóa mạng* | Màn hình thực tế: *3 thanh xám rỗng không có chữ menu tiếng Việt* | Lỗi: Không hiển thị màn hình Cài đặt / Cài đặt chung / Giới thiệu / Khóa mạng
  - `13s-15s` | Voice: *Hiện Không giới hạn SIM là máy Quốc tế, còn hiện SIM bị khóa là máy Lock* | Màn hình thực tế: *Gạch nét đứt giả trong khung đỏ, không có chữ* | Lỗi: Thiếu chữ Không giới hạn SIM và SIM bị khóa
  - `17s-23s` | Voice: *Bước 2: Quyền riêng tư & Bảo mật -> Phân tích & Cải tiến -> Dữ liệu phân tích* | Màn hình thực tế: *3 nút tiếng Anh bịa (User Activity, Data Throughput, System Errors) đứng yên 6 giây* | Lỗi: Sai ngôn ngữ (tiếng Anh bịa) và đứng yên không chuyển màn hình theo từng bước bấm
  - `25s` | Voice: *Không thấy hai dòng panic-full và ResetCounter thì phần cứng đang ổn* | Màn hình thực tế: *Log server tiếng Anh (Network stack ready, Connection refused)* | Lỗi: Không hiển thị đúng từ khóa panic-full và ResetCounter trên màn hình Dữ liệu phân tích
  - `28s-32s` | Voice: *Bước 3: vào Chuyển hoặc đặt lại iPhone, bấm Xóa tất cả nội dung và cài đặt* | Màn hình thực tế: *1 nút đỏ trống trơn có icon nguồn, không có chữ* | Lỗi: Không hiển thị màn hình Chuyển hoặc đặt lại iPhone và nút Xóa tất cả nội dung và cài đặt
  - `41s-46s` | Voice: *Theo dõi Bấm Bừa Mà Hay để mai bấm tiếp nhé!* | Màn hình thực tế: *3 dấu tích đỏ + ô chữ nhật trắng trống không có tên kênh* | Lỗi: Thiếu tên kênh Bấm Bừa Mà Hay / @bambuamahay trên thẻ kết
