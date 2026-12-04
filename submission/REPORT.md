# Báo cáo công bố orders

## R1 · Chất lượng và đối soát

Nguồn số liệu · [quality.json](../results/quality.json), [integration.json](../results/integration.json), [gate.json](../results/gate.json)

Lô tích hợp có 32/4.054 khóa sai accuracy (Q01) và 8/2.000 đơn sai consistency (Q02), cả hai đều `HOLD`. Completeness (Q03) có 9/4.252 lần nhận lỗi và validity (Q04) có 27/4.252, cả hai áp dụng `QUARANTINE`. Uniqueness (Q05) cảnh báo 162/4.090 khóa trùng vì Silver có thể gộp replay cùng payload, còn nâng mọi lỗi trùng lên `HOLD` sẽ chặn cả replay đã xử lý và vẫn cần cách ly riêng nhóm xung đột. Timeliness (Q06) có 60/4.252 lần nhận sai hạn nhưng vẫn `PASS` với tỷ lệ đúng hạn 98,59% so với ngưỡng 95%, đồng thời ghi `late_receipt_notice=WARN`. Gold đối soát số hàng và số tiền theo cutoff, ngày đơn, vùng và tiền tệ vì các chênh lệch giữa nhóm có thể bù nhau ở tổng lô. Trong ca hold, O-1042 là 240.000 VND ở Silver và 480.000 VND trong ứng viên, nên con trỏ vẫn là `gold-prev`.

## R2 · Nguồn đối chứng

Nguồn số liệu · [quarantine.jsonl](../results/quarantine.jsonl), [order_events.jsonl](../data/integration/order_events.jsonl), [payments_ledger.csv](../data/integration/payments_ledger.csv)

Mục Q01 có `ingest_id=orders:0:816` và `raw_ref=order_events.jsonl#L817` dẫn tới đơn `O-00141` tại `source_seq=2`. Giá trị sự kiện là 261.500 VND và trạng thái `paid`, nên lần nhận qua Q04 vì tiền là số nguyên không âm và trạng thái thuộc miền cho phép. Ledger ghi 261.000 VND tại cùng khóa, nên Q01 phát hiện sai 500 VND. Hệ thống thật cần ledger thanh toán có thẩm quyền quản lý, đồng bộ khóa và mốc đối chiếu để có bằng chứng độc lập cho số tiền.

## R3 · Hợp đồng và RACI

Nguồn số liệu · [results.xml](../results/ci/results.xml), [summary.json](../results/ci/summary.json), [ownership.yaml](../contracts/ownership.yaml), [dcc_parity.json](../results/stretch/dcc_parity.json)

Bản `1.5.0` nhận `BREAKING_REQUIRES_MAJOR` vì đổi tên làm consumer mất cột `status` và thêm cột bắt buộc `order_status`. Bản `2.0.0` nhận `MISSING_CONSUMER_APPROVAL` khi thiếu phê duyệt, và nhận `MIGRATION_VERIFIED` khi đủ phê duyệt gắn SHA-256 của candidate và fixture xác nhận mapping. Đề xuất thêm cột mới dạng optional trong `1.5.0`, giữ song song hai cột ít nhất một chu kỳ phát hành và chỉ bỏ cột cũ ở `2.0.0` sau khi `revenue_dashboard`, `cancel_training_set` và `orders_agent` xác nhận đã chuyển đọc. RACI cho thay đổi là `orders_owner=A`, `orders_steward=R`, `platform_custodian=R`, `privacy_officer=C`, ba consumer là bên tham vấn và phải duyệt theo registry. Ở cả ba ca, Datacontract CLI trả mã 1 cho `breaking` và mã 0 cho `ci`, vì công cụ kiểm tính tương thích và dữ liệu đích riêng, còn cổng core xét thêm version, phê duyệt và migration trước khi cho qua.

## R4 · Lineage và độ phủ

Nguồn số liệu · [deck/events.jsonl](../results/lineage/deck/events.jsonl), [deck/impact.json](../results/lineage/deck/impact.json), [full/impact.json](../results/lineage/full/impact.json)

Run `normalize_orders` trong ca deck có ID `7924f02e-8cad-5692-bb04-7b3993fccb16`. Hai cạnh quan sát xác nhận đường `bronze.order_events/after.status` → `silver.orders/status` → `serving.orders_agent/order_status`. Từ `source.orders/status` chỉ kết luận `POSSIBLE_IMPACT` vì độ phủ 2/3 còn thiếu cạnh đi vào Bronze. Ca full có thêm cặp `START` và `COMPLETE` của `ingest_orders` với ánh xạ cột nguồn vào Bronze, đưa độ phủ lên 3/3 và xác nhận tác động tới view.

## R5 · Quyền đọc và lưu giữ

Nguồn số liệu · [audit.jsonl](../results/audit.jsonl), [access.json](../results/access.json), [pii.json](../results/pii.json), [ghi chú pháp lý của lab](../docs/LEGAL_NOTES.md)

`req-01` được `ALLOW_REGION` cho NORTH và trả một hàng với email đã che, còn `req-03` yêu cầu SOUTH từ principal NORTH nên nhận `REGION_DENIED` và thực thi 0 truy vấn. Detector nhận đúng 78 span trên bộ công khai, với 0 báo nhầm và 0 bỏ sót, còn nhãn ODCS cùng danh sách cột được phép giúp loại các cột định danh trực tiếp ngay cả khi detector nhận dạng sai một giá trị. Theo Điều 2 khoản 1 Luật 91/2025/QH15 và Điều 3 Nghị định 356/2025/NĐ-CP, cần kiểm soát họ tên, điện thoại, CCCD, email và các khóa có khả năng nối về hồ sơ cá nhân. View giới hạn vùng, cột và che các mẫu nhận dạng được trong ghi chú, song mã đơn và email đã che vẫn có khả năng liên kết. Theo nguyên tắc giới hạn lưu giữ tại Điều 3 khoản 3 và xóa khi hoàn thành mục đích tại Điều 14 Luật 91, áp dụng mốc 30 ngày của tài liệu lab cho quarantine phục vụ đối soát và phát lại, xóa sớm khi mục đích đã đạt và lưu lý do nếu có legal hold được duyệt. [Luật 91/2025/QH15](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf) · [Nghị định 356/2025/NĐ-CP](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/356-nd.signed.pdf)
