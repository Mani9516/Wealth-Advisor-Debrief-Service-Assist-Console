"""Airflow 2.x: ingest transcripts -> export -> upload to Databricks -> run medallion job.
Drop files named <client_id>__anything.txt in data/inbox."""
import json, os
from datetime import datetime
from pathlib import Path
import requests
from airflow.decorators import dag, task
from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator

HOME = Path(os.getenv("M2C_HOME", "/opt/m2c"))
API = os.getenv("M2C_API", "http://api:8000")
AUTH = ("advisor", os.getenv("APP_PASSWORD", ""))

@dag(schedule="@hourly", start_date=datetime(2026, 1, 1), catchup=False, max_active_runs=1, default_args={"retries": 2})
def meeting_pipeline():
    @task
    def ingest():
        for f in (HOME / "data/inbox").glob("*__*.txt"):  # safe to rerun: API dedupes by hash
            requests.post(f"{API}/meetings", timeout=90, auth=AUTH,
                          json={"client_id": f.name.split("__")[0], "transcript": f.read_text()}).raise_for_status()

    @task
    def export_and_upload():
        from databricks.sdk import WorkspaceClient
        r = requests.get(f"{API}/actions", timeout=90, auth=AUTH)
        r.raise_for_status()
        rows = [{**a, "payload": json.dumps(a["payload"]), "checks": json.dumps(a["checks"])} for a in r.json()]
        out = HOME / "data/actions.jsonl"
        out.write_text("\n".join(map(json.dumps, rows)))
        with out.open("rb") as fh:  # auth: DATABRICKS_HOST / DATABRICKS_TOKEN
            WorkspaceClient().files.upload("/Volumes/main/m2c/landing/actions.jsonl", fh, overwrite=True)
        c = requests.get(f"{API}/clients", timeout=90, auth=AUTH)
        c.raise_for_status()
        out = HOME / "data/clients.jsonl"
        out.write_text("\n".join(map(json.dumps, c.json())))
        with out.open("rb") as fh:
            WorkspaceClient().files.upload("/Volumes/main/m2c/landing/clients.jsonl", fh, overwrite=True)

    ingest() >> export_and_upload() >> DatabricksRunNowOperator(
        task_id="medallion", databricks_conn_id="databricks_default", job_id="{{ var.value.m2c_job_id }}")

meeting_pipeline()
