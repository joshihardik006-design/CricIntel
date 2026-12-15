# CricIntel 1.0 — historical IPL intelligence

The original MySQL practice project is preserved in ../sql. This separate prototype uses real Cricsheet IPL JSON data when imported; the generated database is not committed. No API keys or paid services required.

## Windows PowerShell (from repository root)
```powershell
cd v1
python -m unittest -v
python engine.py import
python engine.py stats --mode batting --limit 10
python engine.py stats --mode bowling --limit 10
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
If the automatic download fails, get the IPL JSON ZIP from https://cricsheet.org/downloads/ and run:
```powershell
python engine.py import --zip "C:\Users\YOUR_NAME\Downloads\ipl_json.zip"
```
No MySQL server is needed. Import builds a local SQLite snapshot atomically. Refresh by repeating the import; the old snapshot stays intact if import fails.

## Architecture
Cricsheet ZIP -> Python JSON parser -> SQLite (matches, players, balls, wickets) -> parameterized SQL engine -> CLI / Streamlit. Stable registry IDs distinguish players across teams and names. Generated files are ignored. SQLite is a deliberately dependency-free starting point; migrate analytical storage to DuckDB/Parquet after profiling.

## Metrics and limitations
All reports cover imported IPL matches only; super overs excluded. Batting balls count non-wide deliveries (including no-balls as a documented initial convention); bowling balls exclude both wides and no-balls. Bowling runs are bat runs plus wides and no-balls; bowler wickets use credited dismissal types only. Batting dismissals include non-striker run-outs but not retired hurt. Fours/sixes exclude non-boundary runs. Undefined rates are NULL. Dot balls are legal deliveries with zero total runs. Matchups count bowler-credited dismissals of the selected striker. These definitions need reconciliation against published scorecards before public launch. Player display names use the first encountered registry alias; stable IDs drive grouping. Venue aliases, innings penalty runs, shortened-match phase logic, complete scorecards, historical team aliases, and live updates are not yet modeled. Unit tests use a deliberately synthetic edge-case fixture; they are not a real-data validation.

## Attribution
Match data: Cricsheet (https://cricsheet.org/), Open Data Commons Attribution License: https://cricsheet.org/licensing/. IPL JSON format: https://cricsheet.org/format/json/. Preserve attribution on derived datasets and displays. Not affiliated with IPL or BCCI.

## Next steps
Run tests and real archive import; reconcile full-season leaders and individual scorecards; add season/player pages, venue and phase filters, cached results, chart and card export; then deploy a free-tier Streamlit prototype subject to hosting limits.
