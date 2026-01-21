import pandas as pd
import pyodbc
import streamlit as st
import random
from datetime import datetime

# Formatting helpers
def format_number(val):
    return "{:,}".format(val)

def get_connection_string():
    # User provided credentials
    server = '10.138.0.5,1433' # added port to force TCP
    database = 'G_PROD_DIGITAL_ASSET_APPROVAL_PLATFORM'
    username = 'gu_vennela_ty78'
    password = 'InTel@1234'
    driver = '{ODBC Driver 17 for SQL Server}'
    # Adding TrustServerCertificate=yes to handle potential self-signed cert issues on the private server
    # Validated working string from diagnostics
    # Removing complex escaping which might be causing issues.
    return f'DRIVER={driver};SERVER={server};DATABASE={database};UID={username};PWD={password};TrustServerCertificate=yes;'

@st.cache_data(ttl=60)
def load_data(use_mock=False):
    """
    Loads data from SQL Server or generates mock data if connection fails or use_mock is True.
    """
    if use_mock:
        return generate_mock_data()

    conn_str = get_connection_string()
    query = """
    SELECT
        CASE WHEN GROUPING(b.BRAND) = 1 THEN 'All' ELSE b.BRAND END AS BRAND,
        CASE WHEN GROUPING(t.TEAM) = 1 THEN 'All' ELSE t.TEAM END AS TEAM,
        CASE WHEN GROUPING(c.CAMPAIGN) = 1 THEN 'All' ELSE c.CAMPAIGN END AS CAMPAIGN,
        CASE WHEN GROUPING(tp.TIME_PERIOD) = 1 THEN 'All' ELSE tp.TIME_PERIOD END AS TIME_PERIOD,
        i.STATUS,
    
        COUNT(DISTINCT CASE WHEN i.TYPE = 'Still' THEN i.asset_id END) AS STILLS_COUNT,
        COUNT(DISTINCT CASE WHEN i.TYPE = 'Video' THEN i.asset_id END) AS VIDEOS_COUNT,
        COUNT(DISTINCT i.asset_id) AS STATUS_COUNT
    
    FROM DM.COMBI cb
    JOIN dbo.ITERATIONS i ON cb.ID = i.COMBI_ID
    JOIN DM.BRAND b ON cb.BRAND_ID = b.ID
    JOIN DM.TEAM t ON cb.TEAM_ID = t.ID
    JOIN DM.CAMPAIGN c ON cb.CAMPAIGN_ID = c.ID
    LEFT JOIN DM.TIMEPERIOD tp ON cb.TIMEPERIOD_ID = tp.ID
    
    WHERE cb.IS_DELETE = 0 AND i.IS_DELETE = 0
    
    GROUP BY GROUPING SETS
    (
        -- Full detail
        (b.BRAND, t.TEAM, c.CAMPAIGN, tp.TIME_PERIOD, i.STATUS),
    
        -- Brand level only (Team, Campaign, Time = All)
        (b.BRAND, i.STATUS),
    
        -- Brand + Team level (Campaign, Time = All)
        (b.BRAND, t.TEAM, i.STATUS),
    
        -- Brand + Team + Campaign level (Time = All)
        (b.BRAND, t.TEAM, c.CAMPAIGN, i.STATUS)
    )
    
    ORDER BY BRAND, TEAM, CAMPAIGN, TIME_PERIOD, STATUS;
    """
    
    # Production Mode: No Mock Data Fallback
    # If connection fails, we let the exception bubble up or show a hard error stop.
    try:
        conn = pyodbc.connect(conn_str, timeout=30)
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        # In production, we want to stop and show the error explicitly as requested
        st.error(f"❌ Database Connection Failed: {e}")
        st.stop()

