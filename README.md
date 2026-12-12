# CricIntel — Cricket SQL Analytics

A MySQL 8+ practice project using synthetic cricket data. This is an AI-assisted educational implementation, not official IPL statistics or a claim of independently completed work.

## Setup
Run these files in MySQL Workbench in order:
1. sql/01_schema.sql
2. sql/02_sample_data.sql
3. sql/03_analysis.sql

The schema script resets the four demo tables in the cricintel database. Use a separate practice database.

## Analysis
20 queries demonstrate filtering, joins, aggregate functions, CASE, CTEs and window functions. The data includes four fictional teams, eight players, four matches and 30 delivery excerpts. These are not complete scorecards.

Example results: Chennai Strikers won both listed matches; Arjun Mehta recorded 27 runs; toss winners won one of four matches.

## Attribution
Original AI-assisted SQL implementation inspired by the topic of [IPL Match Data Analysis in SQL](https://github.com/Salman-Shaik28/IPL-Match-Data-Analysis-in-SQL). No source code copied. Sample data is fictional. MySQL execution has not yet been verified.
