CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    employee  TEXT NOT NULL,
    issue     TEXT NOT NULL,
    status    TEXT NOT NULL CHECK (status IN ('open', 'in progress', 'closed')),
    priority  TEXT NOT NULL CHECK (priority IN ('low', 'normal', 'high'))
);

CREATE TABLE IF NOT EXISTS devices (
    asset_tag   TEXT PRIMARY KEY,
    model       TEXT NOT NULL,
    assigned_to TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS change_requests (
    number    INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id TEXT NOT NULL,
    new_value TEXT NOT NULL,
    status    TEXT NOT NULL DEFAULT 'waiting'
);

INSERT OR IGNORE INTO tickets (ticket_id, employee, issue, status, priority) VALUES
    ('T600', 'Rosa Diaz',   'laptop will not start',   'open',        'normal'),
    ('T601', 'Ken Wu',      'printer jam',             'in progress', 'low'),
    ('T602', 'Priya Shah',  'cannot connect to VPN',   'open',        'high'),
    ('T603', 'Marcus Lee',  'monitor flickering',      'closed',      'low'),
    ('T604', 'Ana Torres',  'email keeps crashing',    'in progress', 'normal'),
    ('T605', 'Ken Wu',      'needs a second monitor',  'open',        'low');

INSERT OR IGNORE INTO devices (asset_tag, model, assigned_to) VALUES
    ('L-1042', 'ThinkPad T14',       'Rosa Diaz'),
    ('P-0007', 'LaserJet 4000',      'Front office'),
    ('L-1055', 'MacBook Air M2',     'Priya Shah'),
    ('M-0310', 'Dell P2422H',        'Marcus Lee'),
    ('L-1061', 'ThinkPad X1 Carbon', 'Ana Torres'),
    ('L-1070', 'ThinkPad T14',       'Ken Wu');