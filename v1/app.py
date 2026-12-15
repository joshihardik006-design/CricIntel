import sqlite3
from contextlib import closing
import streamlit as st
from engine import DB, query, build

st.set_page_config(page_title="CricIntel | IPL Analytics",page_icon="🏏",layout="wide")
st.title("CricIntel | IPL Analytics")
st.caption("Historical ball-by-ball analysis • Data: [Cricsheet](https://cricsheet.org/) • Not an official IPL site")
if not DB.exists():
    st.info("No IPL dataset yet. Download and import the real historical archive to begin.")
    if st.button("Download and import IPL data",type="primary"):
        try:
            with st.spinner("Importing Cricsheet archive..."):
                build()
            st.rerun()
        except Exception as e:
            st.error(f"Import failed: {e}. Try python engine.py import --zip PATH locally.")
    st.stop()
with closing(sqlite3.connect(DB)) as conn:
    matches, deliveries = conn.execute("SELECT (SELECT COUNT(*) FROM matches),COUNT(*) FROM balls").fetchone()
    seasons = [r[0] for r in conn.execute("SELECT DISTINCT season FROM matches ORDER BY season DESC")]
    players = dict(conn.execute("SELECT id,name FROM players WHERE id IN (SELECT batter FROM balls UNION SELECT bowler FROM balls) ORDER BY name"))
    a,b,c = st.columns(3)
    a.metric("Covered matches",matches); b.metric("Recorded deliveries",deliveries); c.metric("Seasons",len(seasons))
    season = st.sidebar.selectbox("Season",["All"]+seasons)
    season = None if season=="All" else season
    view = st.sidebar.radio("Explorer",["Batting","Bowling","Compare batters","Batter vs bowler"])
    if view in ("Batting","Bowling"):
        cols,rows = query(conn,view.lower(),season)
    elif view == "Compare batters":
        ids = st.multiselect("Select batters",list(players),format_func=lambda x: players[x]+" ("+x+")",max_selections=4)
        cols,rows = query(conn,"batting",season)
        rows = [r for r in rows if r[1] in ids]
    else:
        batter = st.selectbox("Batter",list(players),format_func=lambda x: players[x]+" ("+x+")")
        bowler = st.selectbox("Bowler",list(players),format_func=lambda x: players[x]+" ("+x+")")
        cols,rows = query(conn,"matchup",season,batter,bowler)
    st.dataframe([dict(zip(cols,r)) for r in rows],use_container_width=True,hide_index=True)
    if not rows:
        st.info("No records for these filters.")
    st.caption("Super overs excluded. Undefined averages and rates are blank. Coverage follows the imported archive; totals may differ from official records.")
