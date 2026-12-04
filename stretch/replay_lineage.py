import argparse
from collections import defaultdict
import os
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.io import canonical, read_jsonl, write_json
from lib.paths import RESULTS
from lib.runevent import validate


def replay(events, url, out):
    """Nhận đường dẫn JSONL, địa chỉ API và tệp JSON kết quả.
    Trả danh sách mã HTTP đã nhận (theo thứ tự event) và ghi kèm danh sách job vào tệp out.
    Xác thực schema mỗi event trước khi gửi. Phân biệt lỗi HTTP với mã 200 hoặc 201.
    Ca full gửi 8 event. Run A nhận 8 mã HTTP 201.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch7 s75–s82.
    """
    entries = read_jsonl(events)
    target = urlsplit(url)
    if (target.scheme not in {"http", "https"} or not target.hostname or target.username is not None
            or target.query or target.fragment or not target.path.endswith("/lineage")):
        raise ValueError("Expected a Marquez /lineage API URL")
    if not entries:
        raise ValueError("No OpenLineage events to replay")
    for event in entries:
        validate(event)
    codes = []
    for event in entries:
        request = Request(url, canonical(event).encode("utf-8"),
                          headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=10) as response:
            if response.status not in (200, 201):
                raise RuntimeError(f"Unexpected Marquez response: HTTP {response.status}")
            codes.append(response.status)

    api = url.removesuffix("/lineage")
    expected = defaultdict(set)
    for event in entries:
        expected[event["job"]["namespace"], event["job"]["name"]].add(event["run"]["runId"])
    jobs = []
    for (namespace, name), identifiers in sorted(expected.items()):
        endpoint = f"{api}/namespaces/{quote(namespace, safe='')}/jobs/{quote(name, safe='')}"
        with urlopen(endpoint, timeout=10) as response:
            job = json.load(response)
        observed, offset = set(), 0
        while not identifiers <= observed:
            with urlopen(f"{endpoint}/runs?limit=100&offset={offset}", timeout=10) as response:
                page = json.load(response)
            runs = page["runs"]
            observed.update(run["id"] for run in runs)
            offset += len(runs)
            if not runs or offset >= page["totalCount"]:
                break
        if not identifiers <= observed:
            raise RuntimeError(f"Marquez does not list all replayed runs for {name}")
        jobs.append({"namespace": namespace, "name": name, "run_ids": sorted(identifiers),
                     "inputs": job["inputs"], "outputs": job["outputs"]})
    run_ids = sorted({identifier for identifiers in expected.values() for identifier in identifiers})
    write_json(out, {"codes": codes, "jobs": jobs, "run_ids": run_ids})
    return codes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phát lại RunEvent vào Marquez")
    parser.add_argument("--events", type=Path, default=RESULTS / "lineage/full/events.jsonl")
    port = int(os.environ.get("LAB_PORT_BASE", 29200)) + 1
    parser.add_argument("--url", default=f"http://127.0.0.1:{port}/api/v1/lineage")
    parser.add_argument("--out", type=Path, default=RESULTS / "stretch/marquez_jobs.json")
    args = parser.parse_args()
    replay(args.events, args.url, args.out)
