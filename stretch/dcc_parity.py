import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import duckdb
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.harness import ci_matrix
from lib.io import read_yaml, write_json, write_text
from lib.paths import CONTRACTS, FIXTURES, RESULTS, SCHEMAS


def run(out):
    """Nhận thư mục đích cho JUnit và JSON parity.
    Trả danh sách kết quả DCC và core theo ca, đồng thời ghi out/dcc_parity.json dạng
    {"cases": [{"case", "core", "breaking_exit", "ci_exit", ...}], "explanation": "..."}.
    Báo lỗi rõ nếu thiếu CLI. Ghi kết quả CLI kể cả khi phát hiện breaking.
    Ghi 3 ca đối chiếu cho 1 minor và 2 major.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s38–s44.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    installed = os.environ.get("LAB_DCC_BIN") or shutil.which("datacontract")
    uv = shutil.which("uv")
    if installed:
        command = [str(Path(installed).resolve())]
    elif uv:
        command = [uv, "tool", "run", "--python", "3.12",
                   "--from", "datacontract-cli[duckdb]==1.2.12", "datacontract"]
    else:
        raise RuntimeError("Install datacontract-cli[duckdb]==1.2.12 or set LAB_DCC_BIN")

    fixtures = FIXTURES / "cp3"
    base = CONTRACTS / "orders.odcs.yaml"
    cases = []
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        database = work / "orders.duckdb"
        with duckdb.connect(str(database), config={"storage_compatibility_version": "v1.4.0"}) as con:
            con.execute("CREATE TABLE orders AS SELECT * REPLACE (amount_vnd::INTEGER AS amount_vnd) "
                        "FROM read_json_auto(?)", [str(fixtures / "orders_v2.jsonl")])
        for case, core in ci_matrix(work / "core").items():
            candidate = fixtures / ("minor_rename.odcs.yaml" if case == "minor_rename" else "major.odcs.yaml")
            breaking = subprocess.run([*command, "breaking", str(base), str(candidate),
                                       "--no-inline-references"], capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", timeout=90)
            document = read_yaml(candidate)
            document["servers"][0]["database"] = database.name
            adapted = work / f"{case}.odcs.yaml"
            write_text(adapted, yaml.safe_dump(document, sort_keys=False))
            junit = out / f"{case}.xml"
            ci = subprocess.run([*command, "ci", adapted.name, "--server", "lab", "--no-inline-references",
                                 "--json-schema", str(SCHEMAS / "odcs-3.2.0.json"),
                                 "--output-format", "junit", "--output", str(junit)],
                                cwd=work, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=90)
            if breaking.returncode not in (0, 1) or not junit.is_file():
                raise RuntimeError(f"DCC did not produce a comparison for {case}: "
                                   f"{breaking.stderr or ci.stderr or ci.stdout}")
            cases.append({"case": case, "core": core.decision, "core_reason": core.reason,
                          "breaking_exit": breaking.returncode, "ci_exit": ci.returncode})
    write_json(out / "dcc_parity.json", {"cases": cases,
               "explanation": "DCC checks breaking structure and candidate data. The core gate also "
                              "requires an adequate version, digest-bound consumer approvals, and a verified migration."})
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy so chéo datacontract-cli")
    parser.add_argument("--out", type=Path, default=RESULTS / "stretch")
    run(parser.parse_args().out)
