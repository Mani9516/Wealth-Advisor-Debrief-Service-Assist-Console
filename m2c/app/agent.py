"""Rule-based extraction (offline, deterministic). Swap extract() for an LLM later."""
import hashlib, json, re
from .db import connect
TRANSFER_LIMIT = 10_000

def get_portfolio(client_id):
    with connect() as c:
        row = c.execute("SELECT * FROM clients LEFT JOIN client_profile USING(id) LEFT JOIN client_details USING(id) WHERE id=?", (client_id,)).fetchone()
    if not row:
        raise ValueError("Unknown client")
    return dict(row)

def extract(text):
    found = []
    for line in text.splitlines():
        if line.strip().lower().startswith("advisor:"):
            continue  # only client requests become actions
        line = re.sub(r"^\s*[A-Z][\w ]{0,30}:\s*", "", line)
        for s in filter(None, (x.strip() for x in re.split(r"(?<=[.!?])\s+", line))):
            low = s.lower()
            if "beneficiary" in low:
                m = re.search(r"add my (son|daughter|wife|husband|spouse) ([A-Z]\w+(?: [A-Z]\w+)*)", s)
                extra = {"name": m[2], "relation": m[1].title()} if m else {}
                found.append(("beneficiary_update", {"request": s, **extra}))
            elif re.search(r"\b(address|moved to|moving to)\b", low):
                found.append(("address_change", {"request": s}))
            elif "rebalance" in low:
                found.append(("portfolio_rebalance", {"request": s}))
            elif re.search(r"\b(transfer|wire|move)\b", low):
                m = re.search(r"\$\s?([\d,]+(?:\.\d+)?)\s*(k\b)?", low)
                amt = float(m[1].replace(",", "")) * (1000 if m[2] else 1) if m else None
                found.append(("money_transfer", {"request": s, "amount": amt}))
            elif re.search(r"\b(follow up|send|schedule|review)\b", low):
                found.append(("follow_up_task", {"request": s}))
    return found

def describe(kind, p, client):
    if kind == "money_transfer":
        amt = f"${p['amount']:,.0f}" if p["amount"] else "amount unconfirmed"
        return f"Wire {amt} to linked checking (**{client['linked_account']})"
    if kind == "beneficiary_update" and "name" in p:
        return f"Add beneficiary {p['name']} ({p['relation']})"
    return p["request"]

def check(kind, p, client):
    """Returns (notes, blocked). Blocked actions cannot be approved."""
    if kind == "money_transfer":
        amt = p["amount"]
        if not amt:
            return ["No amount found. Confirm with the client."], True
        if amt > client["cash"]:
            return [f"Exceeds available cash of ${client['cash']:,.0f}."], True
        notes = [f"Covered by cash of ${client['cash']:,.0f}."]
        if amt > TRANSFER_LIMIT:
            notes.append("Large transfer: call back the client to verify.")
        return notes, False
    if kind == "beneficiary_update":
        return [f"Current beneficiary: {client['beneficiary']}.", "Signed form required."], False
    return ["No account rules apply."], False

def process(client_id, transcript):
    client = get_portfolio(client_id)
    mid = hashlib.sha256(f"{client_id}|{transcript}".encode()).hexdigest()[:16]
    items = extract(transcript)
    summary = "\n".join(f"- {describe(k, p, client)}" for k, p in items) or "- No open actions."
    with connect() as c:
        new = c.execute("INSERT OR IGNORE INTO meetings(id,client_id,transcript,summary) VALUES(?,?,?,?)",
                        (mid, client_id, transcript, summary)).rowcount
        if new:  # idempotent: reruns never duplicate actions
            bullets = summary
            body = (f"Dear {client['name'].split()[0]},\n\nThank you for your time today. "
                    f"Here is what we discussed:\n{bullets}\n\nNothing changes on your account "
                    "until the required checks are complete.\n\nBest regards,\nYour advisor")
            items.append(("email_draft", {"to": client["email"], "subject": f"Follow-up from our meeting - Account {client_id}", "body": body}))
            for kind, p in items:
                notes, blocked = (["Review wording before approving."], False) if kind == "email_draft" else check(kind, p, client)
                c.execute("INSERT INTO actions(meeting_id,kind,payload,checks,blocked) VALUES(?,?,?,?,?)",
                          (mid, kind, json.dumps(p), json.dumps(notes), blocked))
    return mid

def _decide(c, action_id, approve, reviewer, body):
    a = c.execute("SELECT a.*, m.client_id FROM actions a JOIN meetings m ON m.id=a.meeting_id WHERE a.id=?",
                  (action_id,)).fetchone()
    if not a:
        raise ValueError("Action not found")
    if a["status"] != "pending":
        raise ValueError("Already decided")
    if approve and a["blocked"]:
        raise ValueError("Blocked by account rules")
    p = json.loads(a["payload"])
    if body is not None and a["kind"] == "email_draft":
        p["body"] = body
    c.execute("UPDATE actions SET status=?, payload=?, reviewer=?, decided_at=CURRENT_TIMESTAMP WHERE id=?",
              ("approved" if approve else "rejected", json.dumps(p), reviewer, action_id))
    if approve:  # the only path that writes to the CRM
        c.execute("INSERT INTO crm_activity(action_id,client_id,kind,detail) VALUES(?,?,?,?)",
                  (action_id, a["client_id"], a["kind"], json.dumps(p)))

def decide(action_id, approve, reviewer, body=None):
    with connect() as c:
        _decide(c, action_id, approve, reviewer, body)

def decide_meeting(mid, approve, reviewer, summary=None, body=None):
    """All pending actions of a meeting, in one transaction: all commit or none do."""
    with connect() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM actions WHERE meeting_id=? AND status='pending'", (mid,))]
        if not ids:
            raise ValueError("Nothing pending for this meeting")
        if summary is not None:
            c.execute("UPDATE meetings SET summary=? WHERE id=?", (summary, mid))
        for i in ids:
            _decide(c, i, approve, reviewer, body)
