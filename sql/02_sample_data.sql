USE cricintel;
-- Fictional practice data, not official IPL statistics.
INSERT INTO teams VALUES (1,'Mumbai Mariners'),(2,'Chennai Strikers'),(3,'Bengal Blazers'),(4,'Delhi Chargers');
INSERT INTO players VALUES (1,'Arjun Mehta',1,'Batter'),(2,'Rohan Shah',1,'Bowler'),(3,'Karan Rao',2,'Batter'),(4,'Vikram Nair',2,'Bowler'),(5,'Dev Kapoor',3,'Batter'),(6,'Sameer Khan',3,'Bowler'),(7,'Neel Joshi',4,'Batter'),(8,'Aditya Sen',4,'Bowler');
INSERT INTO matches VALUES (101,2025,'2025-04-01',1,2,1,'field',2,'Mumbai'),(102,2025,'2025-04-05',3,4,3,'bat',3,'Bengaluru'),(103,2025,'2025-04-09',1,3,3,'field',1,'Mumbai'),(104,2025,'2025-04-12',2,4,4,'field',2,'Chennai');
INSERT INTO deliveries VALUES
(1,101,1,0,1,1,1,4,4,0,'none',0,'none'),
(2,101,1,0,2,1,1,4,0,0,'none',0,'none'),
(3,101,1,0,3,1,1,4,6,0,'none',0,'none'),
(4,101,1,0,4,1,1,4,1,0,'none',0,'none'),
(5,101,1,0,5,1,1,4,0,1,'wide',0,'none'),
(6,101,1,0,6,1,1,4,2,0,'none',1,'caught'),
(7,101,2,0,1,2,3,2,4,0,'none',0,'none'),
(8,101,2,0,2,2,3,2,6,0,'none',0,'none'),
(9,101,2,0,3,2,3,2,1,0,'none',0,'none'),
(10,101,2,0,4,2,3,2,4,0,'none',0,'none'),
(11,102,1,0,1,3,5,8,4,0,'none',0,'none'),
(12,102,1,0,2,3,5,8,6,0,'none',0,'none'),
(13,102,1,0,3,3,5,8,0,0,'none',0,'none'),
(14,102,1,0,4,3,5,8,2,0,'none',0,'none'),
(15,102,2,0,1,4,7,6,1,0,'none',0,'none'),
(16,102,2,0,2,4,7,6,0,0,'none',1,'bowled'),
(17,102,2,0,3,4,7,6,4,0,'none',0,'none'),
(18,103,1,0,1,1,1,6,6,0,'none',0,'none'),
(19,103,1,0,2,1,1,6,4,0,'none',0,'none'),
(20,103,1,0,3,1,1,6,0,0,'none',0,'none'),
(21,103,1,0,4,1,1,6,4,0,'none',0,'none'),
(22,103,2,0,1,3,5,2,6,0,'none',0,'none'),
(23,103,2,0,2,3,5,2,0,0,'none',1,'caught'),
(24,103,2,0,3,3,5,2,1,0,'none',0,'none'),
(25,104,1,0,1,2,3,8,4,0,'none',0,'none'),
(26,104,1,0,2,2,3,8,4,0,'none',0,'none'),
(27,104,1,0,3,2,3,8,2,0,'none',0,'none'),
(28,104,2,0,1,4,7,4,6,0,'none',0,'none'),
(29,104,2,0,2,4,7,4,0,0,'none',1,'lbw'),
(30,104,2,0,3,4,7,4,1,0,'none',0,'none');
