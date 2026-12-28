import os, tempfile
os.environ["M2C_DB"] = tempfile.mktemp()
import pytest
from app import agent, db

def test_human_gate():
    db.init()
    agent.process("C002", "Transfer $50,000 today. Please schedule a review.")
    agent.process("C002", "Transfer $50,000 today. Please schedule a review.")
    with db.connect() as c:
        acts = c.execute("SELECT * FROM actions ORDER BY id").fetchall()
        assert len(acts) == 3
        assert c.execute("SELECT COUNT(*) FROM crm_activity").fetchone()[0] == 0
    with pytest.raises(ValueError):
        agent.decide(acts[0]["id"], True, "me")  # over cash balance
    agent.decide(acts[1]["id"], True, "me")
    with pytest.raises(ValueError):
        agent.decide(acts[1]["id"], True, "me")

def test_meeting_gate():
    db.init()
    mid = agent.process("CL-101", "Advisor: Let's review.\nRohan: Add my son Aarav Mehta as a beneficiary. Please transfer $15,000 to checking.")
    agent.decide_meeting(mid, True, "R. Miller")
    with db.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM crm_activity WHERE client_id='CL-101'").fetchone()[0] == 3
    with pytest.raises(ValueError):
        agent.decide_meeting(mid, False, "R. Miller")
