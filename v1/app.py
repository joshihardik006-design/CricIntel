import sqlite3
from contextlib import closing
import pandas as pd
import streamlit as st
from engine import DB, query, build

st.set_page_config(page_title="CricIntel | IPL Intelligence",page_icon="🏏",layout="wide")
st.markdown("### CRICINTEL / IPL")
st.title("The intelligence behind every ball")
st.caption("Historical IPL analytics • [Cricsheet data](https://cricsheet.org/) • Independent, unofficial project")

if not DB.exists():
    st.info("Import the historical IPL dataset to get started.")
    if st.button("Download and import IPL data",type="primary"):
        try:
            with st.spinner("Importing Cricsheet archive..."):
                build()
            st.rerun()
        except Exception as e:
            st.error(f"Import failed: {e}. Try python engine.py import --zip PATH locally.")
    st.stop()

# Include snapshot identity in every cache key, so a rebuilt database is re-read.
snapshot = (DB.stat().st_mtime_ns, DB.stat().st_size)

@st.cache_data(show_spinner=False, max_entries=64)
def stats(version, mode, season=None, batter=None, bowler=None):
    with closing(sqlite3.connect(DB)) as conn:
        cols, rows = query(conn,mode,season,batter,bowler)
    return pd.DataFrame(rows,columns=cols)

@st.cache_data(show_spinner=False)
def catalog(version):
    with closing(sqlite3.connect(DB)) as conn:
        matches, deliveries = conn.execute("SELECT (SELECT COUNT(*) FROM matches),COUNT(*) FROM balls").fetchone()
        seasons = [r[0] for r in conn.execute("SELECT DISTINCT season FROM matches ORDER BY season DESC")]
        batters = dict(conn.execute("SELECT id,name FROM players WHERE id IN (SELECT batter FROM balls UNION SELECT non_striker FROM balls UNION SELECT player FROM wickets) ORDER BY name,id"))
        bowlers = dict(conn.execute("SELECT id,name FROM players WHERE id IN (SELECT bowler FROM balls) ORDER BY name,id"))
        dates = conn.execute("SELECT MIN(date),MAX(date) FROM matches").fetchone()
    return matches,deliveries,seasons,batters,bowlers,dates

@st.cache_data(show_spinner=False,max_entries=64)
def batting_trend(version, ids):
    placeholders = ",".join("?" for _ in ids)
    sql = f"""SELECT m.season AS Season, p.name AS name, b.batter AS id,
        SUM(b.runs) AS Runs FROM balls b JOIN matches m ON m.id=b.match_id
        JOIN players p ON p.id=b.batter WHERE b.batter IN ({placeholders})
        GROUP BY m.season,p.name,b.batter ORDER BY m.season"""
    with closing(sqlite3.connect(DB)) as conn:
        return pd.read_sql_query(sql,conn,params=ids)

def labels(mapping):
    counts = {}
    for name in mapping.values():
        counts[name] = counts.get(name,0)+1
    return {key: name if counts[name]==1 else f"{name} ({key})" for key,name in mapping.items()}

NAMES = {"name":"Player","innings":"Innings","runs":"Runs","balls":"Balls",
         "dismissals":"Dismissals","average":"Average","strike_rate":"Strike rate",
         "fours":"4s","sixes":"6s","wickets":"Wickets","economy":"Economy",
         "dot_pct":"Dot ball %","deliveries":"Recorded deliveries"}

def readable(df,mode):
    out = df.drop(columns=["id"],errors="ignore").rename(columns=NAMES)
    if mode=="bowling":
        out = out.rename(columns={"Runs":"Runs conceded","Balls":"Legal balls"})
    if mode=="matchup":
        out = out.rename(columns={"Dismissals":"Bowler-credited dismissals"})
    return out

def show_table(df,mode,filename):
    out = readable(df,mode)
    st.dataframe(out,width="stretch",hide_index=True)
    st.download_button("Download CSV",out.to_csv(index=False).encode("utf-8"),file_name=filename,mime="text/csv")

matches,deliveries,seasons,batters,bowlers,dates = catalog(snapshot)
bat_names,bowl_names = labels(batters),labels(bowlers)
a,b,c = st.columns(3)
a.metric("Covered matches",f"{matches:,}")
b.metric("Recorded deliveries",f"{deliveries:,}")
c.metric("Seasons",len(seasons))
st.caption(f"Archive match dates: {dates[0]} to {dates[1]} • These coverage totals include all seasons.")
st.divider()
st.sidebar.header("Explore CricIntel")
choice = st.sidebar.selectbox("Season",["All seasons"]+seasons)
season = None if choice=="All seasons" else choice
view = st.sidebar.radio("Navigation",["Batting leaderboard","Bowling leaderboard","Compare batters","Matchup lab"])
st.caption(f"Current selection: {choice}")

if view in ("Batting leaderboard","Bowling leaderboard"):
    mode = "batting" if view=="Batting leaderboard" else "bowling"
    st.header(view)
    df = stats(snapshot,mode,season)
    if df.empty:
        st.info("No records for this season.")
        st.stop()
    name_map = bat_names if mode=="batting" else bowl_names
    df["name"] = df["id"].map(name_map).fillna(df["name"])
    fields = {"Runs":"runs","Average":"average","Strike rate":"strike_rate","Sixes":"sixes"} if mode=="batting" else {"Wickets":"wickets","Economy":"economy","Average":"average","Dot ball %":"dot_pct"}
    f1,f2,f3 = st.columns(3)
    search = f1.text_input("Search player",placeholder="e.g. Kohli")
    min_balls = f2.number_input("Minimum balls",min_value=0,value=100,step=25,help="Batting: balls faced. Bowling: legal balls bowled.")
    metric = f3.selectbox("Rank by",list(fields))
    field = fields[metric]
    low_first = mode=="bowling" and field in ("economy","average")
    df = df[df["balls"]>=min_balls]
    if search:
        df = df[df["name"].str.contains(search,case=False,regex=False,na=False)]
    df = df.sort_values([field,"id"],ascending=[low_first,True],na_position="last")
    if df.empty:
        st.info("No players match your filters.")
        st.stop()
    eligible = df.dropna(subset=[field])
    st.caption(f"{len(df):,} players match filters • Ranking: {metric}")
    if not eligible.empty:
        leader = eligible.iloc[0]
        st.metric(f"Leader • {leader['name']}",f"{leader[field]:,.2f}" if field in ("average","strike_rate","economy","dot_pct") else f"{int(leader[field]):,}")
        st.subheader(f"Top 10 by {metric}")
        chart = eligible.head(10)[["name",field]].rename(columns={"name":"Player",field:metric})
        st.bar_chart(chart,x="Player",y=metric,horizontal=True)
    st.subheader("Full results")
    show_table(df,mode,f"cricintel_{mode}_{season or 'all'}.csv")

elif view=="Compare batters":
    st.header("Player comparison")
    ids = st.multiselect("Choose up to four batters",list(bat_names),format_func=bat_names.get,max_selections=4)
    if not ids:
        st.info("Select players to compare runs, average, strike rate and sixes.")
    else:
        df = stats(snapshot,"batting",season)
        df = df[df["id"].isin(ids)].copy()
        df["name"] = df["id"].map(bat_names).fillna(df["name"])
        if df.empty:
            st.info("None of these batters has records in this season.")
        else:
            missing = set(ids)-set(df["id"])
            if missing:
                st.caption("No selected-season records for: "+", ".join(bat_names[x] for x in ids if x in missing))
            cols = st.columns(len(df))
            for col,(_,row) in zip(cols,df.iterrows()):
                col.subheader(row["name"])
                col.metric("Runs",f"{int(row['runs']):,}")
                col.metric("Average","—" if pd.isna(row["average"]) else f"{row['average']:.2f}")
                col.metric("Strike rate","—" if pd.isna(row["strike_rate"]) else f"{row['strike_rate']:.2f}")
            metric = st.selectbox("Compare metric",["Runs","Average","Strike rate","Sixes"])
            field = {"Runs":"runs","Average":"average","Strike rate":"strike_rate","Sixes":"sixes"}[metric]
            chart = df[["name",field]].dropna().rename(columns={"name":"Player",field:metric})
            if not chart.empty:
                st.bar_chart(chart,x="Player",y=metric)
            show_table(df,"batting",f"cricintel_comparison_{season or 'all'}.csv")
        st.subheader("Career season-by-season runs")
        st.caption("All imported seasons, regardless of the selected-season filter above. Missing seasons remain blank.")
        trend = batting_trend(snapshot,tuple(ids))
        if not trend.empty:
            trend["Player"] = trend["id"].map(bat_names).fillna(trend["name"])
            st.line_chart(trend,x="Season",y="Runs",color="Player")

else:
    st.header("Matchup lab")
    c1,c2 = st.columns(2)
    batter = c1.selectbox("Batter",list(bat_names),format_func=bat_names.get)
    bowler = c2.selectbox("Bowler",list(bowl_names),format_func=bowl_names.get)
    df = stats(snapshot,"matchup",season,batter,bowler)
    r = df.iloc[0]
    if not r["deliveries"]:
        st.info("No recorded deliveries for this pair and season.")
    else:
        st.subheader(f"{bat_names[batter]} vs {bowl_names[bowler]}")
        a,b,c,d = st.columns(4)
        a.metric("Runs",int(r["runs"]))
        b.metric("Balls faced",int(r["balls"]))
        c.metric("Dismissals",int(r["dismissals"]))
        d.metric("Strike rate","—" if pd.isna(r["strike_rate"]) else f"{r['strike_rate']:.2f}")
        if r["balls"]<30:
            st.caption("Small sample: interpret these numbers carefully.")
        show_table(df,"matchup",f"cricintel_matchup_{season or 'all'}.csv")

st.divider()
st.caption("Coverage and player names follow the Cricsheet archive. Super overs excluded; batting balls exclude wides, bowling balls exclude wides and no-balls. Matchups count bowler-credited dismissals only. Undefined rates are blank. Official scorecard reconciliation is pending.")
