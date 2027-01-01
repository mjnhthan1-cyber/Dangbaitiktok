# SỔ KINH NGHIỆM KIỂM DUYỆT VIDEO (AI QA AUDITOR LESSONS)

> Tự động cập nhật mỗi khi AI Agent Kiểm Duyệt (`video-qa-auditor`) phát hiện lỗi. Mọi video mới BẮT BUỘC đọc các quy tắc phòng ngừa dưới đây trước khi viết kịch bản và dựng hình.

## Quy tắc phòng ngừa đang áp dụng (BẮT BUỘC)

1. Với mọi video mẹo có chuỗi thao tác bấm menu trong Cài đặt/ứng dụng điện thoại: BẮT BUỘC tách 1 bước bấm = 1 cảnh màn hình tiếng Việt thật khớp 1:1 với câu voice bằng Phone UI Simulator (Mode B) thay vì NotebookLM Short trừu tượng; chỉ dùng NotebookLM cho video so sánh/kiến thức/mẹo vật lý không cần nhiều màn hình menu chi tiết.
2. Mọi scene template mới trong Phone UI Simulator (như split_compare, hook_visual) PHẢI có CSS đầy đủ (font-size >= 24px cho nội dung, padding/gap chiếm tối thiểu 65% vùng hiển thị màn hình điện thoại, không để trống đen) và hiệu ứng zoom 3D trên ảnh có chữ KHÔNG được vượt quá safe-margin gây cắt chữ ở mép khung.
3. Cấm để 1 cảnh đứng yên > 4 giây hoặc dùng thẻ chữ khô cứng thay cho minh họa thực tế: mỗi câu kể tình huống/hậu quả BẮT BUỘC có ảnh B-roll thực tế tràn viền (full_broll) hoặc giao diện ứng dụng/web mô phỏng thật (icloud_find_ui, faceid_blocked_ui, quick_settings, settings_list) đổi cảnh khớp 1:1 với lời thoại.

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

### [L002] Ngày video: `2027-01-03` (Lần 1 — `hybrid_v5_full_upgrade`)
- **Trạng thái:** `FAIL`
- **Nguyên nhân gốc:** Template HTML/CSS mới thêm trong phone_stage (split_compare và hook_visual) thiếu styling đầy đủ cho thẻ so sánh (dẫn đến chữ siêu nhỏ ~12px, không padding, bị cắt mép trái và trống 80% màn hình đen suốt 25s) và hiệu ứng zoom 3D của hook_visual cắt mất mép phải chữ 'CHECK MÃ iPHONE' và 'iPhone 18 Pro'.
- **Thay đổi đã áp dụng để làm lại:** Chặn xuất bản Attempt 1; yêu cầu sửa triệt để CSS layout của split_compare (2 thẻ lớn căn giữa màn hình, padding/font-size lớn dễ đọc trên điện thoại, badge nhãn phù hợp không dùng dấu X đỏ gây hiểu nhầm) và giảm scale/dùng object-fit contain hoặc safe-margin cho hook_visual để không cắt chữ ở 2 mép.
- **Kinh nghiệm rút ra (Quy tắc cho lần sau):** Mọi scene template mới trong Phone UI Simulator (như split_compare, hook_visual) PHẢI có CSS đầy đủ (font-size >= 24px cho nội dung, padding/gap chiếm tối thiểu 65% vùng hiển thị màn hình điện thoại, không để trống đen) và hiệu ứng zoom 3D trên ảnh có chữ KHÔNG được vượt quá safe-margin gây cắt chữ ở mép khung.
- **Các mốc lỗi chi tiết:**
  - `0.0s-8.8s` | Voice: *Cầm iPhone 17 hay 18 thấy mã ZP/A với X/A đừng vội tưởng máy xách tay nhé, xem ngay cách check mã nước iPhone chuẩn mới nhất.* | Màn hình thực tế: *Cảnh hook_visual (frame_01, frame_02) bị zoom quá sát trong khung điện thoại làm cắt mất chữ 'E' của 'CHECK MÃ iPHONE' và cắt chữ 'o' của 'iPhone 18 Pro -> X/A' ở mép phải.* | Lỗi: hook_visual zoom/crop cắt mất chữ ở mép phải ('CHECK MÃ iPHON...' và 'iPhone 18 Pr...').
  - `25.0s-50.8s` | Voice: *Nhưng lưu ý mới nhất từ iPhone 17 và 18 sẽ không còn mã VN/A nữa. iPhone 17 Series và iPhone Air chuyển sang mã ZP/A... Còn iPhone 18 Series chuyển tiếp sang mã X/A...* | Màn hình thực tế: *Cảnh split_compare (frame_07 đến frame_12) bị lỗi CSS nghiêm trọng: 2 thẻ iPhone 17 ZP/A và iPhone 18 X/A bị co bé tí, chữ ~12px không padding, dính sát mép trái (bị cắt chữ 'hone 17', 'hông còn' ở frame_07), bỏ trống 80% màn hình đen phía dưới.* | Lỗi: Layout split_compare bị vỡ CSS: font chữ quá nhỏ không đọc được, bị cắt mép trái và trống 80% màn hình đen suốt 25 giây (25.0s-50.8s).

### [L003] Ngày video: `2027-01-04` (Lần 1 — `hybrid_v5_full_upgrade_toggles`)
- **Trạng thái:** `FAIL`
- **Nguyên nhân gốc:** Gộp nhiều tình huống kể chuyện vào cùng 1 cảnh tĩnh dài (7-12s) và dùng thẻ chữ split_compare cho thao tác web icloud.com/find thay vì dựng giao diện thật + ảnh minh họa thực tế theo từng câu voice.
- **Thay đổi đã áp dụng để làm lại:** Thêm 3 loại cảnh mới vào phone_simulator.py: full_broll (ảnh điện ảnh thực tế tràn viền có chuyển động camera), icloud_find_ui (giao diện Safari icloud.com/find thật có bản đồ radar + bấm Đánh dấu bị mất + gạch chéo đỏ Xóa khỏi tài khoản), và faceid_blocked_ui (popup Face ID không khớp chặn đổi mật khẩu); tách video 2027-01-04 thành 14 cảnh chi tiết khớp từng tình huống.
- **Kinh nghiệm rút ra (Quy tắc cho lần sau):** Cấm để 1 cảnh đứng yên > 4 giây hoặc dùng thẻ chữ khô cứng thay cho minh họa thực tế: mỗi câu kể tình huống/hậu quả BẮT BUỘC có ảnh B-roll thực tế tràn viền (full_broll) hoặc giao diện ứng dụng/web mô phỏng thật (icloud_find_ui, faceid_blocked_ui, quick_settings, settings_list) đổi cảnh khớp 1:1 với lời thoại.
- **Các mốc lỗi chi tiết:**
  - `0.0s-7.2s` | Voice: *iPhone vừa bị giật, kẻ gian bật chế độ máy bay rồi tắt nguồn...* | Màn hình thực tế: *Chỉ hiển thị 1 ảnh thumbnail tĩnh đứng zoom suốt 7.2s, thiếu cảnh giật điện thoại & bật máy bay* | Lỗi: Thiếu hình ảnh minh họa tình huống thực tế (giật iPhone, bật chế độ máy bay)
  - `23.8s-28.4s` | Voice: *Dù bị tắt nguồn, máy vẫn âm thầm phát tín hiệu qua iPhone người đi ngang...* | Màn hình thực tế: *Đứng yên trên màn hình Cài đặt Tìm iPhone suốt 6.9s* | Lỗi: Không có cảnh minh họa phát sóng tín hiệu ẩn qua người đi ngang
  - `35.2s-38.3s` | Voice: *Kẻ gian có biết mật mã cũng không đổi được mật khẩu Apple* | Màn hình thực tế: *Đứng yên trên màn hình Bảo vệ thiết bị* | Lỗi: Thiếu cảnh mô phỏng popup Face ID từ chối đổi mật khẩu
  - `38.3s-50.4s` | Voice: *Lỡ mất máy vào icloud.com/find, bấm Đánh dấu là bị mất, không xóa tài khoản, thấy vị trí báo công an* | Màn hình thực tế: *Chỉ hiện 2 thẻ chữ gạch đầu dòng tĩnh suốt 12 giây* | Lỗi: Slide chữ khô cứng thay vì giao diện Safari icloud.com/find thật + cảnh báo công an
