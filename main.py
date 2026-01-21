import streamlit as st
import pandas as pd
import plotly.express as px
from streamlit_autorefresh import st_autorefresh
from data_manager import load_data, format_number

# 1. Page Config
st.set_page_config(layout="wide", page_title="Digital Asset Dashboard")

# 2. Styles
with open('styles.css') as f:
    st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# 3. Auto Refresh (1 minute = 60000ms)
count = st_autorefresh(interval=60 * 1000, key="data_refresh")

# 4. Data Loading
# Load data (Live or Mock)
df_raw = load_data(use_mock=False)

# 5. Data Pre-processing
# 5. Data Pre-processing
# Clean up Status in the raw dataframe first
if 'STATUS' in df_raw.columns:
    df_raw['STATUS'] = df_raw['STATUS'].astype(str).str.strip().str.title()
    # Filter out 'None', 'Nan', or empty strings
    df_raw = df_raw[~df_raw['STATUS'].isin(['None', 'Nan', '', 'Null'])]

# Create a granular version ONLY for populating Filter Options
# Granular = No column is 'All'
df_granular_for_filters = df_raw[
    (df_raw['BRAND'] != 'All') & 
    (df_raw['TEAM'] != 'All') & 
    (df_raw['CAMPAIGN'] != 'All') &
    (df_raw['TIME_PERIOD'] != 'All')
].copy()

# 6. Sidebar Filters
st.sidebar.header("Filters")

# Helper to get unique sorted options with 'All' at the top
def get_options(df, column):
    unique_vals = sorted(df[column].dropna().unique().tolist())
    return ['All'] + unique_vals

# Brand Filter
brand_options = get_options(df_granular_for_filters, 'BRAND')
selected_brand = st.sidebar.selectbox("Brand", brand_options, index=0)

# Filter options for next step (Standard Drill-down for UI options only)
if selected_brand != 'All':
    df_brand_sliced = df_granular_for_filters[df_granular_for_filters['BRAND'] == selected_brand]
else:
    df_brand_sliced = df_granular_for_filters

# Team Filter
team_options = get_options(df_brand_sliced, 'TEAM')
selected_team = st.sidebar.selectbox("Team", team_options, index=0)

if selected_team != 'All':
    df_team_sliced = df_brand_sliced[df_brand_sliced['TEAM'] == selected_team]
else:
    df_team_sliced = df_brand_sliced

# Campaign Filter
campaign_options = get_options(df_team_sliced, 'CAMPAIGN')
selected_campaign = st.sidebar.selectbox("Campaign", campaign_options, index=0)

# Period Filter (Independent or dependent? Usually dependent in options)
# We can just show available periods for the current selection
if selected_campaign != 'All':
    df_campaign_sliced = df_team_sliced[df_team_sliced['CAMPAIGN'] == selected_campaign]
else:
    df_campaign_sliced = df_team_sliced

period_options = get_options(df_campaign_sliced, 'TIME_PERIOD')
selected_period = st.sidebar.selectbox("Period", period_options, index=0)

# 7. Data Selection for Charts (The Critical Fix)
# Instead of summing the granular rows (which causes double counting of distinct assets),
# we select the appropriate pre-aggregated rows from SQL based on the active hierarchy.

def get_chart_data(df, brand, team, campaign, period):
    # Case 1: Period is specific -> Must use Granular Data
    # (SQL doesn't provide pre-aggregates for specific periods combined with 'All' parents usually, 
    # and definitely not in the provided grouping sets which treat Time as lowest level)
    if period != 'All':
        mask = (df['BRAND'] != 'All') & (df['TEAM'] != 'All') & \
               (df['CAMPAIGN'] != 'All') & (df['TIME_PERIOD'] != 'All')
        subset = df[mask]
        if brand != 'All': subset = subset[subset['BRAND'] == brand]
        if team != 'All': subset = subset[subset['TEAM'] == team]
        if campaign != 'All': subset = subset[subset['CAMPAIGN'] == campaign]
        subset = subset[subset['TIME_PERIOD'] == period]
        return subset

    # Case 2: Campaign is specific -> Use (Brand, Team, Campaign) Set
    # Note: SQL Set guarantees Time='All'
    if campaign != 'All':
        mask = (df['BRAND'] != 'All') & (df['TEAM'] != 'All') & \
               (df['CAMPAIGN'] != 'All') & (df['TIME_PERIOD'] == 'All')
        subset = df[mask]
        if brand != 'All': subset = subset[subset['BRAND'] == brand]
        if team != 'All': subset = subset[subset['TEAM'] == team]
        subset = subset[subset['CAMPAIGN'] == campaign]
        return subset

    # Case 3: Team is specific -> Use (Brand, Team) Set
    if team != 'All':
        mask = (df['BRAND'] != 'All') & (df['TEAM'] != 'All') & \
               (df['CAMPAIGN'] == 'All') & (df['TIME_PERIOD'] == 'All')
        subset = df[mask]
        if brand != 'All': subset = subset[subset['BRAND'] == brand]
        subset = subset[subset['TEAM'] == team]
        return subset

    # Case 4: Brand is specific -> Use (Brand) Set
    if brand != 'All':
        mask = (df['BRAND'] != 'All') & (df['TEAM'] == 'All') & \
               (df['CAMPAIGN'] == 'All') & (df['TIME_PERIOD'] == 'All')
        subset = df[mask]
        subset = subset[subset['BRAND'] == brand]
        return subset

    # Case 5: Global View -> Sum of (Brand) Set
    # We use the Brand-level rows (filtered where everything else is 'All')
    mask = (df['BRAND'] != 'All') & (df['TEAM'] == 'All') & \
           (df['CAMPAIGN'] == 'All') & (df['TIME_PERIOD'] == 'All')
    return df[mask]

# Get the correctly aggregated data
current_df = get_chart_data(df_raw, selected_brand, selected_team, selected_campaign, selected_period)

# Status Filter (Sidebar)
status_options = get_options(df_granular_for_filters, 'STATUS')
selected_status_sidebar = st.sidebar.selectbox("Status", status_options, index=0)

# Filter by Status if specific
if selected_status_sidebar != 'All':
    df_chart_data = current_df[current_df['STATUS'] == selected_status_sidebar]
else:
    df_chart_data = current_df

# 7. Interaction State Management
# We want to track which status is "Selected" for the KPI cards.
# Priority: Chart Click > Sidebar Filter > Default "Approved"

if "selected_status_interactive" not in st.session_state:
    st.session_state["selected_status_interactive"] = "Approved"

# If Sidebar changes to a specific value, force the interactive state to match (to avoid confusion)
# We can detect change by checking if the sidebar value matches the current *filtered* view? 
# Simplest: If sidebar is specific, it wins.
if selected_status_sidebar != 'All':
    active_status = selected_status_sidebar
else:
    # Use interactive state, defaulting to Approved
    # Validation: Ensure "Approved" exists in current data? 
    # If not, fallback to first available or "Total"? 
    # For now, stick to the requested "Default Approved".
    active_status = st.session_state.get("selected_status_interactive", "Approved")

# 8. Metrics Calculation

# Total Context (matches Sidebar filters except Status if 'All')
total_stills = df_chart_data['STILLS_COUNT'].sum()
total_videos = df_chart_data['VIDEOS_COUNT'].sum()

# Selected Metrics (based on active_status)
if active_status == 'All':
    selected_stills = total_stills
    selected_videos = total_videos
    stills_display_status = "All Categories"
else:
    subset = df_chart_data[df_chart_data['STATUS'] == active_status]
    selected_stills = subset['STILLS_COUNT'].sum()
    selected_videos = subset['VIDEOS_COUNT'].sum()
    stills_display_status = active_status

# Target Metric Calculation: (Approved + Lapsed Approval + Abandoned)
# Note: "Lapsed Approval" might need to be checked against actual data values (e.g. "Lapsed" vs "Lapsed Approval")
# Based on screenshot: "Approved", "Lapsed Approval", "Abandoned"
target_statuses = ['Approved', 'Lapsed Approval', 'Abandoned']
target_subset = df_chart_data[df_chart_data['STATUS'].isin(target_statuses)]

target_numerator_stills = target_subset['STILLS_COUNT'].sum()
target_numerator_videos = target_subset['VIDEOS_COUNT'].sum()

# Denominator (Target) - NOT PROVIDED in SQL. 
# Implementing dynamic lookup based on user request:
# Swiffer: Stills=100, Movies=15
# Native: Stills=420, Movies=180

targets_map = {
    'Swiffer': {'stills': 100, 'videos': 15},
    'NATIVE': {'stills': 420, 'videos': 180} # Using NATIVE uppercase as seen in debug output
}

# Determine Target based on selection
if selected_brand == 'All':
    # Sum of all known targets if All is selected
    target_val_stills = sum(t['stills'] for t in targets_map.values())
    target_val_videos = sum(t['videos'] for t in targets_map.values())
else:
    # Get specific target or default to 0 if unknown brand
    # Handle casing just in case (e.g. 'Native' vs 'NATIVE')
    # The debug output showed 'NATIVE' (uppercase), so we try to match that or title case.
    t = targets_map.get(selected_brand, targets_map.get(selected_brand.upper(), {'stills': 0, 'videos': 0}))
    target_val_stills = t['stills']
    target_val_videos = t['videos']

# 9. Layout Implementation

# Create two main columns for the dashboard body (Sidebar is handled automatically)
col_left, col_right = st.columns(2)

# --- LEFT COLUMN: STILLS ---
with col_left:
    # 1. Target KPI Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>Stills : {format_number(target_numerator_stills)} / {format_number(target_val_stills)}</h3>
        <p class="subtext">Approved + Lapsed Approval + Abandoned / Target</p>
    </div>
    """, unsafe_allow_html=True)

    # 2. Total Count Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>{format_number(total_stills)}</h3>
        <p class="label">Total Stills Count</p>
    </div>
    """, unsafe_allow_html=True)

    # 3. Selected Status Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>{stills_display_status} – {format_number(selected_stills)}</h3>
        <p class="label">selected stills</p>
    </div>
    """, unsafe_allow_html=True)

    # 4. Chart
    chart_df_stills = df_chart_data.groupby('STATUS')['STILLS_COUNT'].sum().reset_index()
    chart_df_stills['Color'] = chart_df_stills['STATUS'].apply(
        lambda x: '#2b5cdd' if x == active_status else '#1da1f2' 
    )

    fig_stills = px.bar(
        chart_df_stills, 
        x='STATUS', 
        y='STILLS_COUNT', 
        title="Stills Count by STATUS",
        text_auto=True,
    )
    fig_stills.update_traces(marker_color=chart_df_stills['Color'], textposition='outside')
    fig_stills.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis_title=None,
        yaxis_title="Stills Count",
        margin=dict(t=30, l=0, r=0, b=0),
        height=350,
        font=dict(family="Segoe UI")
    )
    st.plotly_chart(fig_stills, on_select="rerun", key="stills_chart", width=None, use_container_width=True)


# --- RIGHT COLUMN: MOVIES (VIDEOS) ---
with col_right:
    # 1. Target KPI Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>Movies : {format_number(target_numerator_videos)} / {format_number(target_val_videos)}</h3> 
        <p class="subtext">Approved + Lapsed Approval + Abandoned / Target</p>
    </div>
    """, unsafe_allow_html=True)

    # 2. Total Count Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>{format_number(total_videos)}</h3>
        <p class="label">Total Movies Count</p>
    </div>
    """, unsafe_allow_html=True)

    # 3. Selected Status Card
    st.markdown(f"""
    <div class="kpi-card">
        <h3>{stills_display_status} – {format_number(selected_videos)}</h3>
        <p class="label">selected movies</p>
    </div>
    """, unsafe_allow_html=True)

    # 4. Chart
    chart_df_videos = df_chart_data.groupby('STATUS')['VIDEOS_COUNT'].sum().reset_index()
    chart_df_videos['Color'] = chart_df_videos['STATUS'].apply(
        lambda x: '#2b5cdd' if x == active_status else '#1da1f2' 
    )
    
    fig_videos = px.bar(
        chart_df_videos, 
        x='STATUS', 
        y='VIDEOS_COUNT', 
        title="Movies Count by STATUS",
        text_auto=True
    )
    fig_videos.update_traces(marker_color=chart_df_videos['Color'], textposition='outside')
    fig_videos.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis_title=None,
        yaxis_title="Movies Count",
        margin=dict(t=30, l=0, r=0, b=0),
        height=350,
        font=dict(family="Segoe UI")
    )
    st.plotly_chart(fig_videos, on_select="rerun", key="videos_chart", width=None, use_container_width=True)

# Handle Interactions (Keep existing logic mostly, just adapt to new cards)
# Note: The interactions update 'selected_status_interactive' which is read at the top of the script
if "stills_chart" in st.session_state and st.session_state.stills_chart['selection']['points']:
             point = st.session_state.stills_chart['selection']['points'][0]
             clicked_status = point.get('x')
             if clicked_status and clicked_status != st.session_state.get("selected_status_interactive"):
                 st.session_state["selected_status_interactive"] = clicked_status
                 st.rerun()

if "videos_chart" in st.session_state and st.session_state.videos_chart['selection']['points']:
             point = st.session_state.videos_chart['selection']['points'][0]
             clicked_status = point.get('x')
             if clicked_status and clicked_status != st.session_state.get("selected_status_interactive"):
                 st.session_state["selected_status_interactive"] = clicked_status
                 st.rerun()
