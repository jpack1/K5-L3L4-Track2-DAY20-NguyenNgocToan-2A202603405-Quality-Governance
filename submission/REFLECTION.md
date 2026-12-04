# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm | `opa test policy/` phát hiện rule của chính sách đặt trùng tên với dữ liệu mẫu cùng package Rego. Phần kiểm danh tính và vùng được chuyển thành hàm nhận đầu vào, giúp tránh xung đột và để đầu ra quyết định chỉ mang quyền, lý do cùng vùng nếu được phép. |
| Một giới hạn còn lại | Phát hiện theo mẫu không nhận ra mọi định dạng trong ghi chú tự do, ví dụ số điện thoại viết bằng chữ. Giá trị bị bỏ sót có thể đi qua cột ghi chú được phép đọc. Nhãn hợp đồng và projection bảo vệ các cột cấu trúc riêng như điện thoại và CCCD. |
| Mức dùng AI theo RULES | Codex hỗ trợ triển khai mã core và stretch, xử lý lỗi và soạn báo cáo. Bằng chứng được sinh từ harness, đối chiếu với kiểm thử công khai, ledger, JUnit, RunEvent và audit. Báo cáo là bản nháp do AI hỗ trợ để người nộp đọc lại và xác nhận trước khi nộp. |
