USE cricintel;
-- 1. Match schedule
SELECT m.match_id,m.match_date,t1.team_name AS team1,t2.team_name AS team2 FROM matches m JOIN teams t1 ON t1.team_id=m.team1_id JOIN teams t2 ON t2.team_id=m.team2_id ORDER BY m.match_date;
-- 2. Matches played
SELECT t.team_name,COUNT(*) AS played FROM teams t JOIN matches m ON t.team_id IN(m.team1_id,m.team2_id) GROUP BY t.team_id,t.team_name;
-- 3. Win percentage
SELECT t.team_name,COUNT(m.match_id) AS played,SUM(CASE WHEN m.winner_id=t.team_id THEN 1 ELSE 0 END) AS wins,ROUND(100.0*SUM(CASE WHEN m.winner_id=t.team_id THEN 1 ELSE 0 END)/NULLIF(COUNT(m.match_id),0),2) AS win_percentage FROM teams t LEFT JOIN matches m ON t.team_id IN(m.team1_id,m.team2_id) GROUP BY t.team_id,t.team_name ORDER BY win_percentage DESC;
-- 4. Top run scorers
SELECT p.player_name,SUM(d.batsman_runs) AS runs FROM players p JOIN deliveries d ON p.player_id=d.batter_id GROUP BY p.player_id,p.player_name ORDER BY runs DESC LIMIT 10;
-- 5. Boundaries
SELECT p.player_name,SUM(d.batsman_runs=4) AS fours,SUM(d.batsman_runs=6) AS sixes FROM players p JOIN deliveries d ON p.player_id=d.batter_id GROUP BY p.player_id,p.player_name;
-- 6. Batting strike rate
SELECT p.player_name,ROUND(100.0*SUM(d.batsman_runs)/NULLIF(SUM(d.extra_type<>'wide'),0),2) AS strike_rate FROM players p JOIN deliveries d ON p.player_id=d.batter_id GROUP BY p.player_id,p.player_name ORDER BY strike_rate DESC;
-- 7. Bowler wickets
SELECT p.player_name,COUNT(*) AS wickets FROM deliveries d JOIN players p ON p.player_id=d.bowler_id WHERE d.is_wicket=1 AND d.wicket_type IN('bowled','caught','lbw','stumped') GROUP BY p.player_id,p.player_name ORDER BY wickets DESC;
-- 8. Runs conceded
SELECT p.player_name,SUM(d.batsman_runs+CASE WHEN d.extra_type IN('wide','no_ball') THEN d.extra_runs ELSE 0 END) AS conceded FROM deliveries d JOIN players p ON p.player_id=d.bowler_id GROUP BY p.player_id,p.player_name;
-- 9. Team runs in recorded excerpts
SELECT match_id,innings,batting_team_id,SUM(batsman_runs+extra_runs) AS runs FROM deliveries GROUP BY match_id,innings,batting_team_id;
-- 10. High-scoring overs
SELECT match_id,innings,over_number,SUM(batsman_runs+extra_runs) AS runs FROM deliveries GROUP BY match_id,innings,over_number ORDER BY runs DESC LIMIT 10;
-- 11. Toss and match winners
SELECT COUNT(*) AS wins FROM matches WHERE toss_winner_id=winner_id;
-- 12. Toss winner success rate
SELECT ROUND(100.0*SUM(toss_winner_id=winner_id)/NULLIF(COUNT(*),0),2) AS win_pct FROM matches;
-- 13. Toss decision
SELECT toss_decision,COUNT(*) AS games,SUM(toss_winner_id=winner_id) AS wins FROM matches GROUP BY toss_decision;
-- 14. Venues
SELECT venue,COUNT(*) AS games FROM matches GROUP BY venue;
-- 15. Innings totals
SELECT innings,SUM(batsman_runs+extra_runs) AS runs FROM deliveries GROUP BY innings;
-- 16. Dot balls
SELECT ROUND(100.0*SUM(batsman_runs+extra_runs=0 AND extra_type NOT IN('wide','no_ball'))/NULLIF(SUM(extra_type NOT IN('wide','no_ball')),0),2) AS dot_ball_pct FROM deliveries;
-- 17. Extras
SELECT extra_type,SUM(extra_runs) AS runs FROM deliveries WHERE extra_type<>'none' GROUP BY extra_type;
-- 18. Scoring categories
SELECT delivery_id,CASE WHEN batsman_runs=6 THEN 'Six' WHEN batsman_runs=4 THEN 'Four' WHEN batsman_runs=0 THEN 'No bat runs' ELSE 'Other runs' END AS category FROM deliveries;
-- 19. Top batter per team
WITH runs AS (SELECT p.team_id,p.player_name,SUM(d.batsman_runs) AS total_runs FROM players p JOIN deliveries d ON d.batter_id=p.player_id GROUP BY p.team_id,p.player_id,p.player_name), ranked AS (SELECT runs.*,DENSE_RANK() OVER(PARTITION BY team_id ORDER BY total_runs DESC) AS rnk FROM runs) SELECT t.team_name,r.player_name,r.total_runs FROM ranked r JOIN teams t ON t.team_id=r.team_id WHERE r.rnk=1;
-- 20. Match result and toss winner
SELECT m.match_id,t1.team_name AS team1,t2.team_name AS team2,wt.team_name AS winner,tt.team_name AS toss_winner,m.toss_decision FROM matches m JOIN teams t1 ON t1.team_id=m.team1_id JOIN teams t2 ON t2.team_id=m.team2_id JOIN teams wt ON wt.team_id=m.winner_id JOIN teams tt ON tt.team_id=m.toss_winner_id ORDER BY m.match_id;
