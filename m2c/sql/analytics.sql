-- Approval funnel by action type
SELECT kind, COUNT(*) proposed, SUM(status='approved') approved, SUM(status='rejected') rejected, SUM(blocked) blocked
FROM actions GROUP BY kind;
-- Oldest work waiting for review
SELECT c.name, a.kind, m.created_at FROM actions a JOIN meetings m ON m.id=a.meeting_id
JOIN clients c ON c.id=m.client_id WHERE a.status='pending' ORDER BY m.created_at;
-- Clients, AUM and cash by risk profile
SELECT d.risk_profile, COUNT(*) clients, SUM(p.aum) total_aum, ROUND(AVG(c.cash)) avg_cash
FROM clients c JOIN client_profile p USING(id) JOIN client_details d USING(id)
GROUP BY d.risk_profile ORDER BY total_aum DESC;
-- Top 5 clients by AUM
SELECT c.name, d.city, p.aum FROM clients c JOIN client_profile p USING(id) JOIN client_details d USING(id)
ORDER BY p.aum DESC LIMIT 5;
