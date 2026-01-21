import pandas as pd
from data_manager import load_data
import streamlit as st

st.set_page_config(layout="wide")
st.title("Debug: Count Verification")

# Load raw data
df = load_data(use_mock=False)

st.write("### Raw Data Sample", df.head())

st.write("### distinct 'All' values in columns")
st.write(f"Brands: {df['BRAND'].unique()}")
st.write(f"Teams: {df['TEAM'].unique()}")

# Check 1: Compare SQL 'Brand' Aggregates vs Python Sum of Granular
st.subheader("Comparison: Brand Level Counts")

# Get SQL Aggregated Rows for Brand (where Team, Campaign, Time are 'All', but Brand != 'All')
# The query groups by (BRAND, STATUS) in set 2. 
# Wait, the query output has 'All' strings.

# Logic in main.py:
# df_granular = df where NO column is 'All'
df_granular = df[
    (df['BRAND'] != 'All') & 
    (df['TEAM'] != 'All') & 
    (df['CAMPAIGN'] != 'All') &
    (df['TIME_PERIOD'] != 'All')
].copy()

# Logic for SQL Aggregates (Brand Level)
# We want rows where BRAND != 'All' but TEAM='All', CAMPAIGN='All', TIME_PERIOD='All'
# (and STATUS is never 'All' per the query grouping sets)
df_sql_brand = df[
    (df['BRAND'] != 'All') & 
    (df['TEAM'] == 'All') & 
    (df['CAMPAIGN'] == 'All') &
    (df['TIME_PERIOD'] == 'All')
].copy()

# Group by Brand and Status to compare
py_sum = df_granular.groupby(['BRAND']).sum(numeric_only=True)[['STILLS_COUNT', 'VIDEOS_COUNT']]
sql_sum = df_sql_brand.groupby(['BRAND']).sum(numeric_only=True)[['STILLS_COUNT', 'VIDEOS_COUNT']]

comparison = py_sum.join(sql_sum, lsuffix='_Py', rsuffix='_SQL')
comparison['Diff_Stills'] = comparison['STILLS_COUNT_Py'] - comparison['STILLS_COUNT_SQL']
comparison['Diff_Videos'] = comparison['VIDEOS_COUNT_Py'] - comparison['VIDEOS_COUNT_SQL']

st.write(comparison)

if comparison['Diff_Stills'].abs().sum() > 0 or comparison['Diff_Videos'].abs().sum() > 0:
    st.error("MISMATCH DETECTED: Python sum does not match SQL pre-aggregated totals!")
else:
    st.success("Brand Level Counts Match")


# Check 2: Total Counts
st.subheader("Comparison: Total Counts")
# SQL doesn't return a global 'All' row for everything?
# Searching grouping sets:
# 1. (b.BRAND, t.TEAM, c.CAMPAIGN, tp.TIME_PERIOD, i.STATUS) -> Granular
# 2. (b.BRAND, i.STATUS) -> Brand Level
# 3. (b.BRAND, t.TEAM, i.STATUS)
# 4. (b.BRAND, t.TEAM, c.CAMPAIGN, i.STATUS)

# It seems the SQL query DOES NOT compute a global 'All Brands' total row.
# So we can only compare at the Brand level (Highest level available).

