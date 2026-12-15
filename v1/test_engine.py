import sqlite3
import unittest
from engine import SCHEMA, ingest, query

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executescript(SCHEMA)
        def ball(r=0, extras=None, wickets=None, non_boundary=False):
            extras = extras or {}
            return {"batter":"A","bowler":"B","non_striker":"C",
                    "runs":{"batter":r,"extras":sum(extras.values()),"total":r+sum(extras.values()),"non_boundary":non_boundary},
                    "extras":extras,"wickets":wickets or []}
        doc = {"info":{"season":"2025","dates":["2025-01-01"],"teams":["X","Y"],
                       "registry":{"people":{"A":"a","B":"b","C":"c"}}},
               "innings":[{"team":"X","overs":[{"over":0,"deliveries":[
                   ball(4),ball(extras={"wides":1}),ball(2,{"noballs":1}),
                   ball(4,non_boundary=True),ball(extras={"byes":2}),
                   ball(wickets=[{"kind":"run out","player_out":"C"}]),
                   ball(wickets=[{"kind":"caught","player_out":"A"}])]}]},
                   {"team":"X","super_over":True,"overs":[{"over":0,"deliveries":[ball(6)]}]}]}
        ingest(self.conn,"fixture",doc)
    def test_batting(self):
        cols,rows = query(self.conn,"batting","2025")
        records = {r[1]:dict(zip(cols,r)) for r in rows}
        self.assertEqual(records["a"]["runs"],10)
        self.assertEqual(records["a"]["balls"],6)
        self.assertEqual(records["a"]["fours"],1)
        self.assertEqual(records["a"]["average"],10)
        self.assertEqual(records["c"]["dismissals"],1)
    def test_bowling(self):
        cols,rows = query(self.conn,"bowling")
        r = dict(zip(cols,rows[0]))
        self.assertEqual((r["balls"],r["runs"],r["wickets"]),(5,12,1))
    def test_matchup(self):
        cols,rows = query(self.conn,"matchup",batter="a",bowler="b")
        r = dict(zip(cols,rows[0]))
        self.assertEqual((r["runs"],r["dismissals"],r["balls"]),(10,1,6))
    def test_season(self):
        self.assertEqual(query(self.conn,"batting","2099")[1],[])
if __name__ == "__main__":
    unittest.main()
