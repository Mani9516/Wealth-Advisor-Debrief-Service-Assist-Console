CREATE TABLE IF NOT EXISTS clients(id TEXT PRIMARY KEY, name TEXT, email TEXT, cash REAL, account_type TEXT, beneficiary TEXT);
INSERT OR IGNORE INTO clients VALUES
('C001','Priya Sharma','priya@example.com',85000,'IRA','Rohan Sharma'),
('C002','David Chen','david@example.com',12000,'Brokerage','None on file');
CREATE TABLE IF NOT EXISTS meetings(id TEXT PRIMARY KEY, client_id TEXT, transcript TEXT, summary TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY, meeting_id TEXT, kind TEXT, payload TEXT, checks TEXT, blocked INT,
 status TEXT DEFAULT 'pending', reviewer TEXT, decided_at TEXT);
CREATE TABLE IF NOT EXISTS crm_activity(id INTEGER PRIMARY KEY, action_id INT UNIQUE, client_id TEXT, kind TEXT, detail TEXT, synced_at TEXT DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS client_profile(id TEXT PRIMARY KEY, aum REAL, linked_account TEXT);
INSERT OR IGNORE INTO clients VALUES
('CL-101','Rohan Mehta','rohan@example.com',45000,'Brokerage','None on file'),
('CL-204','Sarah Jenkins','sarah@example.com',60000,'IRA','None on file'),
('CL-118','Marcus Vance','marcus@example.com',22000,'Brokerage','None on file');
INSERT OR IGNORE INTO client_profile VALUES ('CL-101',1250000,'4821'),('CL-204',890000,'7730'),
('CL-118',430000,'1156'),('C001',640000,'3302'),('C002',210000,'9044');
-- decided actions and CRM rows cannot be changed
CREATE TRIGGER IF NOT EXISTS actions_locked BEFORE UPDATE ON actions WHEN OLD.status<>'pending' BEGIN SELECT RAISE(ABORT,'locked'); END;
CREATE TRIGGER IF NOT EXISTS actions_keep BEFORE DELETE ON actions BEGIN SELECT RAISE(ABORT,'locked'); END;
CREATE TRIGGER IF NOT EXISTS crm_no_update BEFORE UPDATE ON crm_activity BEGIN SELECT RAISE(ABORT,'locked'); END;
CREATE TRIGGER IF NOT EXISTS crm_no_delete BEFORE DELETE ON crm_activity BEGIN SELECT RAISE(ABORT,'locked'); END;

INSERT OR IGNORE INTO clients VALUES
('C003','Ananya Iyer','ananya@example.com',72000,'Brokerage','None on file'),
('C004','Vikram Singh','vikram@example.com',18000,'IRA','None on file'),
('C005','Emily Carter','emily@example.com',95000,'Trust','None on file'),
('C006','James Okafor','james@example.com',33000,'Brokerage','None on file'),
('C007','Neha Verma','neha@example.com',27000,'IRA','None on file'),
('C008','Carlos Ramirez','carlos@example.com',51000,'Brokerage','None on file'),
('C009','Mei Lin','mei@example.com',120000,'Trust','None on file');
INSERT OR IGNORE INTO client_profile VALUES
('C003',980000,'5561'),
('C004',350000,'2087'),
('C005',2100000,'6412'),
('C006',560000,'7854'),
('C007',410000,'9320'),
('C008',760000,'4471'),
('C009',3200000,'1189');
CREATE TABLE IF NOT EXISTS client_details(id TEXT PRIMARY KEY, city TEXT, risk_profile TEXT, client_since INT);
INSERT OR IGNORE INTO client_details VALUES
('CL-101','Chicago','Moderate',2019),
('CL-204','Boston','Conservative',2017),
('CL-118','Denver','Growth',2021),
('C001','Pune','Moderate',2020),
('C002','Seattle','Growth',2022),
('C003','Bengaluru','Growth',2023),
('C004','Delhi','Conservative',2018),
('C005','New York','Moderate',2015),
('C006','Austin','Growth',2024),
('C007','Indore','Conservative',2022),
('C008','Miami','Moderate',2020),
('C009','San Jose','Growth',2016);
