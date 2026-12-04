from collections import defaultdict

from lib.clock import parse_utc


def check_training(rows):
    """Nhận các hàng kèm order_id, feature_id, split và hai mốc UTC.
    Trả {"decision": "HOLD" hoặc "PASS", "future_features": [feature_id, đã sắp xếp],
    "overlap_orders": [order_id, đã sắp xếp]}.
    Feature đúng mốc dự báo được chấp nhận. Một đơn có thể có nhiều hàng trong cùng split.
    Một đơn xuất hiện ở 2 split dẫn đến HOLD.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch8 s83–s92.
    """
    splits, future = defaultdict(set), set()
    for row in rows:
        splits[row["order_id"]].add(row["split"])
        if parse_utc(row["available_at"]) > parse_utc(row["prediction_at"]):
            future.add(row["feature_id"])
    overlaps = sorted(order for order, labels in splits.items() if len(labels) > 1)
    return {"decision": "HOLD" if future or overlaps else "PASS",
            "future_features": sorted(future), "overlap_orders": overlaps}
