import base64, json, os, secrets
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from . import agent, db

@asynccontextmanager
async def lifespan(_):
    db.init()
    yield
app = FastAPI(title="Meeting-to-CRM", lifespan=lifespan)

@app.middleware("http")
async def require_password(request, call_next):
    """If APP_PASSWORD is set, ask for it (user name: advisor)."""
    password = os.getenv("APP_PASSWORD")
    if password:
        want = b"Basic " + base64.b64encode(f"advisor:{password}".encode())
        if not secrets.compare_digest(request.headers.get("authorization", "").encode(), want):
            return Response(status_code=401, headers={"WWW-Authenticate": "Basic"})
    return await call_next(request)

class Meeting(BaseModel):
    client_id: str
    transcript: str = Field(min_length=10, max_length=50_000)

class Decision(BaseModel):
    approve: bool
    reviewer: str = Field(min_length=1)
    body: str | None = None

def rows(sql, *args):
    with db.connect() as c:
        return [dict(r) for r in c.execute(sql, args)]

@app.get("/")
def home():
    return FileResponse(db.ROOT / "ui" / "index.html")

@app.get("/clients")
def clients():
    return rows("SELECT * FROM clients LEFT JOIN client_profile USING(id) LEFT JOIN client_details USING(id) ORDER BY id DESC")

@app.post("/meetings")
def ingest(m: Meeting):
    try:
        return {"meeting_id": agent.process(m.client_id, m.transcript)}
    except ValueError as e:
        raise HTTPException(404, str(e))

@app.get("/actions")
def actions():
    out = rows("SELECT a.*, c.name client, c.id client_id FROM actions a JOIN meetings m ON m.id=a.meeting_id "
               "JOIN clients c ON c.id=m.client_id ORDER BY a.id DESC")
    for a in out:
        a["payload"], a["checks"] = json.loads(a["payload"]), json.loads(a["checks"])
    return out

@app.post("/actions/{action_id}/decide")
def decide(action_id: int, d: Decision):
    try:
        agent.decide(action_id, d.approve, d.reviewer, d.body)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}

class MeetingDecision(Decision):
    summary: str | None = None

@app.get("/meetings/{mid}")
def meeting(mid: str):
    found = rows("SELECT * FROM meetings WHERE id=?", mid)
    if not found:
        raise HTTPException(404, "Unknown meeting")
    acts = rows("SELECT * FROM actions WHERE meeting_id=? ORDER BY id", mid)
    for a in acts:
        a["payload"], a["checks"] = json.loads(a["payload"]), json.loads(a["checks"])
        a["label"] = None if a["kind"] == "email_draft" else agent.describe(
            a["kind"], a["payload"], agent.get_portfolio(found[0]["client_id"]))
    return {**found[0], "actions": acts}

@app.post("/meetings/{mid}/decide")
def decide_meeting(mid: str, d: MeetingDecision):
    try:
        agent.decide_meeting(mid, d.approve, d.reviewer, d.summary, d.body)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}

@app.get("/audit")
def audit():
    return rows("""SELECT MAX(a.id) rec, c.name, c.id client_id, GROUP_CONCAT(a.kind, ', ') kinds,
        m.summary, a.status, a.decided_at, a.reviewer
        FROM actions a JOIN meetings m ON m.id=a.meeting_id JOIN clients c ON c.id=m.client_id
        WHERE a.status<>'pending' AND a.kind<>'email_draft'
        GROUP BY m.id, a.status ORDER BY a.decided_at DESC, rec DESC""")
