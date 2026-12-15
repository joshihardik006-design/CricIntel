"""IPL historical analytics, using Python's built-in SQLite."""
import argparse
import json
import sqlite3
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "ipl.sqlite"
URL = "https://cricsheet.org/downloads/ipl_json.zip"
SCHEMA = """
CREATE TABLE matches(id TEXT PRIMARY KEY, season TEXT NOT NULL, date TEXT,
 venue TEXT, team1 TEXT, team2 TEXT, winner TEXT);
CREATE TABLE players(id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE balls(match_id TEXT, innings INTEGER, seq INTEGER, over_no INTEGER,
 team TEXT, batter TEXT, bowler TEXT, non_striker TEXT, runs INTEGER,
 total INTEGER, wide INTEGER, noball INTEGER, charged INTEGER, boundary INTEGER,
 PRIMARY KEY(match_id, innings, seq));
CREATE TABLE wickets(match_id TEXT, innings INTEGER, seq INTEGER, player TEXT,
 bowler TEXT, kind TEXT, credited INTEGER);
CREATE INDEX ball_batter ON balls(batter);
CREATE INDEX ball_bowler ON balls(bowler);
CREATE INDEX wicket_player ON wickets(player);
CREATE INDEX wicket_bowler ON wickets(bowler);
CREATE INDEX ball_pair ON balls(batter,bowler);
"""
CREDITED = {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
NOT_OUT = {"retired hurt", "retired not out", "absent hurt"}

def ingest(conn, match_id, doc):
    info = doc["info"]
    registry = info["registry"]["people"]
    conn.executemany("INSERT OR IGNORE INTO players VALUES (?,?)",
                     [(pid,name) for name,pid in registry.items()])
    teams = info["teams"]
    conn.execute("INSERT INTO matches VALUES (?,?,?,?,?,?,?)",
                 (match_id,str(info["season"]),str(info["dates"][0]),
                  info.get("venue"),teams[0],teams[1],info.get("outcome",{}).get("winner")))
    for i, innings in enumerate(doc.get("innings",[]),1):
        if innings.get("super_over"):
            continue
        seq = 0
        for over in innings["overs"]:
            for d in over["deliveries"]:
                seq += 1
                e = d.get("extras",{})
                r = d["runs"]
                if r["batter"] + r["extras"] != r["total"]:
                    raise ValueError(f"Run total mismatch in {match_id}")
                batter,bowler,non = (registry[d[k]] for k in ("batter","bowler","non_striker"))
                boundary = r["batter"] if r["batter"] in (4,6) and not r.get("non_boundary") else 0
                conn.execute("INSERT INTO balls VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (match_id,i,seq,over["over"],innings["team"],batter,bowler,non,
                     r["batter"],r["total"],int(bool(e.get("wides"))),
                     int(bool(e.get("noballs"))),r["batter"]+e.get("wides",0)+e.get("noballs",0),boundary))
                for w in d.get("wickets",[]):
                    kind = w["kind"]
                    if kind not in NOT_OUT:
                        conn.execute("INSERT INTO wickets VALUES (?,?,?,?,?,?,?)",
                            (match_id,i,seq,registry[w["player_out"]],bowler,kind,int(kind in CREDITED)))

def build(archive=None, db=DB):
    """Build a fresh snapshot; failed imports never overwrite the old database."""
    db = Path(db)
    db.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=db.parent) as tmp:
        tmp = Path(tmp)
        if archive is None:
            archive = tmp / "ipl.zip"
            with urllib.request.urlopen(URL,timeout=90) as response, archive.open("wb") as out:
                while chunk := response.read(1024*1024):
                    out.write(chunk)
        target = tmp / "ipl.sqlite"
        conn = sqlite3.connect(target)
        try:
            conn.executescript(SCHEMA)
            with conn, zipfile.ZipFile(archive) as z:
                count = 0
                for name in sorted(z.namelist()):
                    if not name.endswith(".json"):
                        continue
                    doc = json.loads(z.read(name))
                    if doc["info"].get("event",{}).get("name") != "Indian Premier League":
                        continue
                    ingest(conn,Path(name).stem,doc)
                    count += 1
                if not count or not conn.execute("SELECT COUNT(*) FROM balls").fetchone()[0]:
                    raise ValueError("No IPL deliveries found in archive")
            result = conn.execute("SELECT (SELECT COUNT(*) FROM matches), COUNT(*) FROM balls").fetchone()
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Database integrity check failed")
        finally:
            conn.close()
        target.replace(db)
    return result

def query(conn, mode="batting", season=None, batter=None, bowler=None):
    """Return column names and rows; filters use stable Cricsheet IDs."""
    if mode not in ("batting","bowling","matchup"):
        raise ValueError("Unknown query mode")
    conditions, params = [], []
    for field,value in (("m.season",season),("b.batter",batter),("b.bowler",bowler)):
        if value is not None:
            conditions.append(field+"=?")
            params.append(value)
    where = " AND ".join(conditions) or "1=1"
    base = "WITH selected AS (SELECT b.* FROM balls b JOIN matches m ON m.id=b.match_id WHERE "+where+"), "
    if mode == "batting":
        # Count all dismissals of the player, including non-striker run-outs.
        if batter is not None or bowler is not None:
            raise ValueError("Use matchup mode for player-pair filtering")
        sql = base + """
        appearances AS (
          SELECT match_id,innings,batter AS id FROM selected
          UNION SELECT match_id,innings,non_striker AS id FROM selected
          UNION SELECT w.match_id,w.innings,w.player FROM wickets w
          JOIN selected s USING(match_id,innings,seq)),
        apps AS (SELECT id,COUNT(*) innings FROM appearances GROUP BY id),
        bat AS (SELECT batter id,SUM(runs) runs,SUM(1-wide) balls,
          SUM(boundary=4) fours,SUM(boundary=6) sixes FROM selected GROUP BY batter),
        outs AS (SELECT w.player id,COUNT(*) dismissals FROM wickets w
          JOIN selected s USING(match_id,innings,seq) GROUP BY w.player)
        SELECT p.name,p.id,a.innings,COALESCE(b.runs,0) runs,COALESCE(b.balls,0) balls,
          COALESCE(o.dismissals,0) dismissals,
          ROUND(1.0*COALESCE(b.runs,0)/NULLIF(o.dismissals,0),2) average,
          ROUND(100.0*b.runs/NULLIF(b.balls,0),2) strike_rate,
          COALESCE(b.fours,0) fours,COALESCE(b.sixes,0) sixes
        FROM apps a JOIN players p ON p.id=a.id LEFT JOIN bat b ON b.id=a.id
        LEFT JOIN outs o ON o.id=a.id ORDER BY runs DESC,p.id"""
    elif mode == "bowling":
        sql = base + """
        bowl AS (SELECT bowler id,SUM(wide=0 AND noball=0) balls,
          SUM(charged) runs,SUM(total=0 AND wide=0 AND noball=0) dots
          FROM selected GROUP BY bowler),
        wk AS (SELECT w.bowler id,SUM(w.credited) wickets FROM wickets w
          JOIN selected s USING(match_id,innings,seq) GROUP BY w.bowler)
        SELECT p.name,p.id,b.balls,b.runs,COALESCE(w.wickets,0) wickets,
          ROUND(6.0*b.runs/NULLIF(b.balls,0),2) economy,
          ROUND(1.0*b.runs/NULLIF(w.wickets,0),2) average,
          ROUND(100.0*b.dots/NULLIF(b.balls,0),2) dot_pct
        FROM bowl b JOIN players p ON p.id=b.id LEFT JOIN wk w ON w.id=b.id
        ORDER BY wickets DESC,p.id"""
    else:
        if not batter or not bowler:
            raise ValueError("Matchup requires both player IDs")
        sql = base + """
        agg AS (SELECT COUNT(*) deliveries,SUM(runs) runs,SUM(1-wide) balls,
          SUM(boundary=4) fours,SUM(boundary=6) sixes FROM selected),
        wk AS (SELECT COUNT(*) dismissals FROM wickets w
          JOIN selected s USING(match_id,innings,seq)
          WHERE w.credited=1 AND w.player=s.batter)
        SELECT deliveries,COALESCE(runs,0) runs,COALESCE(balls,0) balls,
          dismissals,ROUND(100.0*runs/NULLIF(balls,0),2) strike_rate,
          COALESCE(fours,0) fours,COALESCE(sixes,0) sixes FROM agg CROSS JOIN wk"""
    cur = conn.execute(sql,params)
    return [d[0] for d in cur.description],cur.fetchall()

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command",required=True)
    p = sub.add_parser("import"); p.add_argument("--zip",type=Path)
    p = sub.add_parser("stats"); p.add_argument("--mode",choices=["batting","bowling"],default="batting")
    p.add_argument("--season"); p.add_argument("--limit",type=int,default=20)
    a = parser.parse_args()
    if a.command == "import":
        print("Imported matches and deliveries:",build(a.zip))
    else:
        if not DB.exists():
            parser.error("Import IPL data first")
        with sqlite3.connect(DB) as conn:
            cols, rows = query(conn,a.mode,a.season)
        print(json.dumps([dict(zip(cols,r)) for r in rows[:max(0,a.limit)]],indent=2))
if __name__ == "__main__":
    main()
