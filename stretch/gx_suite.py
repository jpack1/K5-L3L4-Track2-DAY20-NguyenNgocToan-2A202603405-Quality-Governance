from lib.db import STATUSES


def check(rows):
    """Nhận các hàng mẫu trong phạm vi Q03–Q05.
    Trả success boolean của GX Checkpoint.
    Xét cả số tiền sai kiểu và khóa ghép.
    Hai hàng trùng một khóa tạo 1 nhóm lỗi.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch3 s20–s31.
    """
    import great_expectations as gx
    import pandas as pd

    frame = pd.DataFrame.from_records(
        [{"order_id": row.get("order_id"), "source_seq": row.get("source_seq"),
          "customer_id": row.get("customer_id"), "status": row.get("status"),
          "amount_valid": type(row.get("amount_vnd")) is int and 0 <= row["amount_vnd"] < 2**63}
         for row in rows],
        columns=["order_id", "source_seq", "customer_id", "status", "amount_valid"],
    )
    if frame.empty:
        return False
    context = gx.get_context(mode="ephemeral")
    source = context.data_sources.add_pandas("orders_pandas")
    asset = source.add_dataframe_asset("orders")
    batch = asset.add_batch_definition_whole_dataframe("receipts")
    suite = context.suites.add(gx.ExpectationSuite(name="orders_quality"))
    expectation = gx.expectations
    for rule in (
        expectation.ExpectColumnValuesToNotBeNull(column="customer_id"),
        expectation.ExpectColumnValuesToMatchRegex(column="customer_id", regex=r"\S"),
        expectation.ExpectColumnValuesToBeInSet(column="amount_valid", value_set=[True]),
        expectation.ExpectColumnValuesToNotBeNull(column="status"),
        expectation.ExpectColumnValuesToBeInSet(column="status", value_set=list(STATUSES)),
        expectation.ExpectCompoundColumnsToBeUnique(column_list=["order_id", "source_seq"], ignore_row_if="never"),
    ):
        suite.add_expectation(rule)
    definition = context.validation_definitions.add(
        gx.ValidationDefinition(name="orders_receipts", data=batch, suite=suite)
    )
    checkpoint = context.checkpoints.add(gx.Checkpoint(name="orders_gate", validation_definitions=[definition]))
    return bool(checkpoint.run(batch_parameters={"dataframe": frame}).success)
