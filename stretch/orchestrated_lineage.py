"""S11: lineage cấp orchestrator. Mô phỏng sự kiện mà provider OpenLineage của Airflow 3 phát ra.

Một DAG run có job tên dag_id, jobType DAG. Mỗi task có job tên "{dag_id}.{task_id}", jobType TASK,
và facet parent trỏ về DAG run (root cũng là DAG run). Nhờ đó Marquez/DataHub nối task với DAG.
Hằng số và hàm kiểm nằm ở stretch/ol_facets.py; runId dùng lib.clock.run_id(batch, job).
"""

from collections import defaultdict
from datetime import timedelta

from lib.clock import parse_utc, run_id
from lib.runevent import dataset, to_wire
from lib.types import DatasetRef, RunContext
from stretch.ol_facets import JOB_TYPE_SCHEMA, NAMESPACE, PARENT_SCHEMA, PRODUCER


def dag_run_events(dag_id: str, logical_date: str, tasks: list, failed_task: str | None = None) -> list:
    """Nhận dag_id, logical_date UTC dạng "...Z", danh sách task theo thứ tự chạy
    [{"task_id", "inputs": [tên dataset], "outputs": [tên dataset]}] và task lỗi (nếu có).
    Trả danh sách RunEvent 2-0-2 theo thứ tự thời gian:
    DAG START, rồi mỗi task START và COMPLETE (task lỗi phát FAIL, các task sau không chạy),
    cuối cùng DAG COMPLETE hoặc FAIL.

    Quy ước:
    - batch = "{dag_id}/{logical_date}"; runId = run_id(batch, tên job).
    - eventTime = logical_date + i giây, i là chỉ số sự kiện trong danh sách (0, 1, 2, ...).
    - job.facets.jobType: processingType "BATCH", integration "AIRFLOW", jobType "DAG" hoặc "TASK".
    - Sự kiện task có run.facets.parent: run.runId và job của DAG, root cũng trỏ về DAG run.
    - Dataset dùng namespace NAMESPACE, facets rỗng. Sự kiện DAG không có inputs/outputs.
    Mọi facet có _producer = PRODUCER và _schemaURL đúng phiên bản. validate_full phải qua.

    Khi bị kẹt, xem docs/STRETCH.md mục S11 và tài liệu Airflow OpenLineage "Job hierarchy".
    """
    batch = f"{dag_id}/{logical_date}"
    start = parse_utc(logical_date)
    events = []
    dag = {"run": {"runId": run_id(batch, dag_id)}, "job": {"namespace": NAMESPACE, "name": dag_id}}
    parent = {"_producer": PRODUCER, "_schemaURL": PARENT_SCHEMA, **dag, "root": dag}

    def emit(job, kind, event_type, inputs=(), outputs=()):
        context = RunContext(run_id(batch, job), job, start + timedelta(seconds=len(events)))
        event = to_wire(context, event_type, [dataset(DatasetRef(NAMESPACE, name)) for name in inputs],
                        [dataset(DatasetRef(NAMESPACE, name)) for name in outputs])
        event["job"]["facets"]["jobType"] = {
            "_producer": PRODUCER, "_schemaURL": JOB_TYPE_SCHEMA,
            "processingType": "BATCH", "integration": "AIRFLOW", "jobType": kind,
        }
        if kind == "TASK":
            event["run"]["facets"]["parent"] = parent
        events.append(event)

    if failed_task is not None and not any(task["task_id"] == failed_task for task in tasks):
        raise ValueError(f"Unknown failed task: {failed_task}")
    emit(dag_id, "DAG", "START")
    for task in tasks:
        job = f"{dag_id}.{task['task_id']}"
        emit(job, "TASK", "START", task["inputs"])
        if task["task_id"] == failed_task:
            emit(job, "TASK", "FAIL", task["inputs"])
            break
        emit(job, "TASK", "COMPLETE", task["inputs"], task["outputs"])
    emit(dag_id, "DAG", "FAIL" if failed_task is not None else "COMPLETE")
    return events


def derive_task_graph(events: list) -> list:
    """Nhận danh sách sự kiện do dag_run_events tạo.
    Chỉ xét sự kiện COMPLETE của task (có facet parent). Một cạnh nối task A → task B khi một output
    của A là input của B và cả hai cùng DAG run. Trả [{"upstream", "downstream", "dataset"}]
    với upstream/downstream là tên job, sắp theo (upstream, downstream, dataset).
    """
    producers, consumers = defaultdict(set), defaultdict(set)
    for event in events:
        parent = event["run"]["facets"].get("parent")
        if event["eventType"] != "COMPLETE" or not parent:
            continue
        run = parent["run"]["runId"]
        job = event["job"]["name"]
        for reference in event["outputs"]:
            producers[run, reference["namespace"], reference["name"]].add(job)
        for reference in event["inputs"]:
            consumers[run, reference["namespace"], reference["name"]].add(job)
    edges = {(upstream, downstream, key[2]) for key in producers.keys() & consumers.keys()
             for upstream in producers[key] for downstream in consumers[key] if upstream != downstream}
    return [{"upstream": upstream, "downstream": downstream, "dataset": name}
            for upstream, downstream, name in sorted(edges)]
