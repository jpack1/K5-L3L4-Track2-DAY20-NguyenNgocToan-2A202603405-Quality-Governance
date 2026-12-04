import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.contracts import load_contract
from lib.db import STATUSES
from lib.io import canonical, read_jsonl, write_json, write_text
from lib.llm import draft
from lib.paths import CONTRACTS, DATA, RESULTS
from stretch.draft_review import review


def run(out):
    """Nhận thư mục results cần ghi bản nháp, đối chiếu và usage.
    Trả danh sách vấn đề từ bản nháp so với hợp đồng chuẩn.
    Xử lý YAML sai hoặc YAML bọc trong code fence. Mặc định mock.
    Mẫu tối đa 50 lần nhận cho bản nháp mock có 4 sai lệch.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và B-M1 s97.
    """
    sample = []
    for envelope in read_jsonl(DATA / "integration/order_events.jsonl")[:50]:
        row = envelope.get("after") if isinstance(envelope, dict) else None
        if not isinstance(row, dict):
            continue
        amount, status, currency = row.get("amount_vnd"), row.get("status"), row.get("currency")
        sample.append({"amount_vnd": amount if type(amount) is int else None,
                       "status": status if status in STATUSES else None,
                       "currency": currency if currency in ("VND", "USD") else None})
    messages = [
        {"role": "system", "content": "Return only an ODCS 3.2.0 YAML draft for orders."},
        {"role": "user", "content": "Review the order_id key, amount_vnd required flag, status enum "
         "and phone classification. Samples omit identifiers and free text: " + canonical(sample)},
    ]
    reply = draft(messages, out).strip()
    fenced = re.fullmatch(r"\x60{3}(?:yaml|yml)?[ \t]*\r?\n(.*?)\r?\n\x60{3}", reply, re.I | re.S)
    content = fenced[1] if fenced else reply
    write_text(out / "stretch/draft.odcs.yaml", content + "\n")
    try:
        document = yaml.safe_load(content)
        if document.get("kind") != "DataContract" or document.get("apiVersion") != "v3.2.0":
            raise ValueError("Expected an ODCS 3.2.0 DataContract")
        issues = review(document, load_contract(CONTRACTS / "orders.odcs.yaml"),
                        load_contract(CONTRACTS / "customers.odcs.yaml"))
    except (yaml.YAMLError, ValueError, AttributeError, KeyError, IndexError, TypeError):
        issues = ["INVALID_DRAFT"]
    write_json(out / "stretch/draft_review.json", {"issues": issues})
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="So bản nháp ODCS với hợp đồng chuẩn")
    parser.add_argument("--out", type=Path, default=RESULTS)
    print("\n".join(run(parser.parse_args().out)))
