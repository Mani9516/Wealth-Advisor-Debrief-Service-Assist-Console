# Wealth Advisor Debrief & Service Assist Console

Turns a client meeting transcript into proposed account actions and a follow-up email.
Nothing reaches the CRM until an advisor approves it.

`Transcript -> extract actions -> check account rules -> draft email -> human approval -> CRM + audit log`

## The problem (Morgan Stanley use case)
After each client meeting, a financial advisor has to write up notes, list action items, email the
client and update the CRM. In June 2024, Morgan Stanley Wealth Management announced
[AI @ Morgan Stanley Debrief](https://www.morganstanley.com/press-releases/ai-at-morgan-stanley-debrief-launch)
for this work: with client consent, it takes meeting notes, surfaces action items, drafts an email for
the advisor to edit and send, and saves a note to Salesforce.

## What this project does about it
| Post-meeting task | This demo |
|---|---|
| Write up the meeting | Builds an editable summary from the client's requests |
| Find action items | Keyword rules extract them |
| Check they are safe | Cash, transfer size and form checks |
| Email the client | Drafts an editable email (not sent) |
| Update the CRM | Writes to a local table after approval |

This is an independent learning project inspired by that use case. It is not affiliated with or
endorsed by Morgan Stanley, uses no Morgan Stanley data or code, and is not a copy of their system.

## Features
- 12 mock clients, each with a sample transcript
- Actions: money transfer, beneficiary update, address change, portfolio rebalance, follow-up task
- Editable meeting summary and email draft
- Approve or reject a whole meeting in one step
- Database triggers block changes to decided records

## Tech stack
| Layer | Tool |
|---|---|
| API | Python, FastAPI |
| Database | SQLite (SQL) |
| UI | HTML, CSS, JavaScript |
| Orchestration | Apache Airflow 2.x |
| Analytics | Databricks (bronze, silver, gold) |
| Agent tool | MCP server (read-only) |

## Project structure
    app/          api.py, agent.py (rules), db.py, mcp_server.py
    ui/           index.html
    sql/          schema.sql, analytics.sql
    dags/         meeting_pipeline.py
    databricks/   medallion.py
    data/inbox/   transcripts named <client_id>__name.txt
    test_flow.py  approval gate tests
    render.yaml   deployment config

## Run locally
    pip install -r requirements.txt
    uvicorn app.api:app --reload     # http://localhost:8000
    pytest test_flow.py

## Account rules
- Transfer above available cash, or with no amount: blocked
- Transfer over $10,000: flagged for a client callback
- Beneficiary update: signed form required
- Lines starting with `Advisor:` are not turned into actions
- One blocked action means the whole meeting can only be rejected

## API
| Method | Path | Purpose |
|---|---|---|
| GET | /clients | Client details |
| POST | /meetings | Process a transcript |
| GET | /meetings/{id} | Meeting and its actions |
| POST | /meetings/{id}/decide | Approve or reject a meeting |
| GET | /actions | All actions |
| POST | /actions/{id}/decide | Decide one action |
| GET | /audit | Audit log |

## Data pipeline
**Airflow** (hourly): reads `data/inbox`, posts to the API, uploads `actions.jsonl` and
`clients.jsonl` to Databricks, then runs the medallion job.

1. Copy `dags/` into Airflow.
2. Install `apache-airflow-providers-databricks` and `databricks-sdk`.
3. Set `M2C_HOME`, `M2C_API`, `APP_PASSWORD` (if used), `DATABRICKS_HOST`, `DATABRICKS_TOKEN`,
   variable `m2c_job_id` and connection `databricks_default`.

**Databricks**: create schema `main.m2c` and volume `main.m2c.landing`, import
`databricks/medallion.py` and create a job for it.

## Deploy on Render
1. Push this folder to GitHub, with `render.yaml` at the root.
2. In Render: New > Blueprint, pick the repository and enter `APP_PASSWORD`.
3. Open the site and sign in as `advisor`.

On the free plan, SQLite data is lost on restart, redeploy or idle spin-down.

## Limitations (demo)
- Mock data only. Do not enter real client information.
- One shared password; the reviewer name is fixed as `R. Miller`.
- Extraction uses keyword rules, not an LLM.
- No speech-to-text: paste or drop in text transcripts.
- The CRM is a local table and no email is sent.
