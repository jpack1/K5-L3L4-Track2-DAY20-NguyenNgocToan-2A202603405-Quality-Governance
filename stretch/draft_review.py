from lib.contracts import contract_columns, contract_primary_key, enum
from lib.types import Contract


def review(document: dict, orders: Contract, customers: Contract) -> list[str]:
    """Nhận document ODCS dự thảo (dict đọc từ YAML) và hai đối tượng Contract chuẩn
    (lib.contracts.load_contract), không phải dict.
    Trả danh sách mã sai lệch, mỗi mã tối đa một lần: PHONE_CLASSIFICATION (nhãn phone khác
    customers), AMOUNT_REQUIRED (required của amount_vnd khác orders), STATUS_ENUM (miền status
    khác orders), PRIMARY_KEY (khóa chính khác orders). Bản nháp không đọc được thành hợp đồng
    được ghi nhận ở run() bằng mã INVALID_DRAFT.
    So cả thuộc tính thiếu và miền enum thiếu giá trị.
    Bản nháp mock có 4 sai lệch, trong đó enum status thiếu 1 giá trị.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và B-M1 s97.
    """
    draft = Contract(document, "")
    proposed = contract_columns(draft)
    reference = contract_columns(orders)
    phone = contract_columns(customers)["phone"]
    status = enum(proposed.get("status", {}))
    expected_status = enum(reference["status"])
    statuses = None if status is None else set(status)
    expected_statuses = None if expected_status is None else set(expected_status)
    checks = {
        "PHONE_CLASSIFICATION": proposed.get("phone", {}).get("classification") != phone["classification"],
        "AMOUNT_REQUIRED": bool(proposed.get("amount_vnd", {}).get("required"))
        != bool(reference["amount_vnd"].get("required")),
        "STATUS_ENUM": statuses != expected_statuses,
        "PRIMARY_KEY": contract_primary_key(draft) != contract_primary_key(orders),
    }
    return [code for code, differs in checks.items() if differs]
