import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import altair as alt 
import requests
from io import BytesIO
from PIL import Image
from typing import Optional

# page configuration
st.set_page_config(
    page_title= "Oscars Data Dashboard",
    page_icon=":trophy:",
    layout="wide",
    initial_sidebar_state="expanded"
)

# style metrics - used gen AI to help understand how to style metrics
st.markdown("""
<style>
/* Label text -> gold */
div[data-testid="stMetricLabel"] {
    color: #ffd700 !important;
    font-weight: 500 !important;
}
/* Value text -> white */
div[data-testid="stMetricValue"] {
    color: #ffd700 !important;
    font-weight: 500 !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
.chart-box {
    border: 2px solid #FFD700;
    border-radius: 12px;
    padding: 15px;
    margin-bottom: 20px;
}
</style>
""", unsafe_allow_html=True)

# add sidebar 
st.sidebar.image("https://images.ctfassets.net/mqgaq446dh9d/7DL6EKAktKOXcsYg9zUCfh/016ec24a47782481568467e9c7579179/Oscars_-_Secondary_Logo.jpeg?w=3840&q=80&fm=jpg", width=300)
st.sidebar.title("Award Year Filter")

# enable dark theme
alt.themes.enable("dark")

# load data
main_df = pd.read_csv('data/clean_oscars.csv')
# keep award_year numeric for plotting; also add decade
main_df['award_year'] = pd.to_numeric(main_df['award_year'], errors='coerce')
main_df['decade'] = (main_df['award_year'] // 10) * 10
demographics_df = pd.read_csv('data/clean_oscars_demographics.csv')

# sidebar slider for award_year range
min_year = int(main_df['award_year'].min())
max_year = int(main_df['award_year'].max())
year_range = st.sidebar.slider(
    "Select Award Year Range",
    min_value=min_year,
    max_value=max_year,
    value=(min_year, max_year),
    step=1
)

# page title with dynamic years reflecting slider 
st.title(f"🏆 The Oscars Overview ({year_range[0]} – {year_range[1]})")
st.caption("Welcome to the Oscars Data Dashboard! Here you can explore various metrics and visualisations related to the Oscars.")

# Filter dataframes based on slider
filtered_df = main_df[(main_df['award_year'] >= year_range[0]) & (main_df['award_year'] <= year_range[1])]
filtered_demographics_df = demographics_df[(demographics_df['award_year'] >= year_range[0]) & (demographics_df['award_year'] <= year_range[1])]

# key metrics
metric_cols = st.columns(5)
with metric_cols[0]:
    st.metric(
        label = "Total Winners",
        value = filtered_df[filtered_df['winner']==True].shape[0],
        border=True
        )
with metric_cols[1]:
    st.metric(
        label = "Total Nominations",
        value= filtered_df.shape[0],
        border= True
        )
with metric_cols[2]:
    st.metric(
        label = "Ceremonies",
        value= filtered_df["ceremony"].max(),
        border= True
        )
with metric_cols[3]:
    st.metric(
        label = "Canonical Categories",
        value= filtered_df['canonical_category'].nunique(),
        border= True
    )   
with metric_cols[4]:
    st.metric(
        label = "Unique Films",
        value= filtered_df['film'].nunique(),
        border= True
        )
    
# here I used gen AI to help understand how to display the films nominated film_id column to 
# IMDBs title id

API_KEY = st.secrets.get("OMDB_API_KEY", "")

# function to get poster URL from OMDb API using IMDb ID
@st.cache_data(show_spinner=False)
def poster_url_from_imdb(imdb_id: str) -> Optional[str]:
    """Return poster URL via OMDb for an IMDb title id like 'tt3783958'."""
    if not API_KEY:
        return None
    r = requests.get("https://www.omdbapi.com/", params={"i": imdb_id, "apikey": API_KEY}, timeout=10)
    data = r.json()
    url = data.get("Poster")
    return None if (not url or url == "N/A") else url

# function to fetch image from url
def fetch_image(url: str) -> Optional[Image.Image]: 
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return Image.open(BytesIO(resp.content))
    except Exception:
        return None

st.subheader("Top Films by Nominations", divider="grey")

if not API_KEY:
    st.warning("Add OMDB_API_KEY to `.streamlit/secrets.toml` to display posters.")
else:
    # rank films by nominations
    picks = (
        filtered_df.dropna(subset=['film_id'])
               .loc[filtered_df['film_id'].astype(str).str.startswith('tt')]  # valid IMDb IDs
               .groupby(['film', 'film_id'], dropna=False)
               .size().reset_index(name='noms')
               .sort_values(['noms', 'film'], ascending=[False, True])
               .head(12)
    )

    # prepare items: only keep entries with a real poster URL
    items = []
    COLS, ROWS = 6, 5
    target = COLS * ROWS
    for _, row in picks.iterrows():
        url = poster_url_from_imdb(str(row['film_id']))
        if not url:
            continue
        items.append({
            'title': row['film'],
            'imdb': row['film_id'],
            'url': url
        })
        if len(items) >= target:
            break

    idx = 0
    for r in range(ROWS):
        cols = st.columns(COLS, gap="small")
        for c in range(COLS):
            with cols[c]:
                if idx < len(items):
                    it = items[idx]
                    if it['url']:
                        st.image(it['url'], use_container_width=True)
                    else:
                        st.empty()
                idx += 1
                
# visualisations

# setting up oscars colour scheme
oscars_colors = ["#FFD700", "#444444", "#FFFFFF"]

# set up columns for visualisations
visual_cols = st.columns(2, gap="small")
with visual_cols[0]:
    with st.container(border=True):
        film_nom_count = (filtered_df.groupby('film').size().reset_index(name="nominations").sort_values(by="nominations", ascending=False).head(20))

        fig = px.bar(
            
            film_nom_count, 
            x="nominations",
            y="film",
            orientation="h",
            color_discrete_sequence=[oscars_colors[0]],
            title = "Top 20 Films with the Most Nominations",
            labels={
                "nominations": "Number of Nominations",
                "film": "Film Title"
            }
            )

        st.plotly_chart(fig, use_container_width=True)
    

with visual_cols[1]:
    with st.container(border=True):
        award_group_counts = (filtered_df.groupby('award_class').size().reset_index(name='count'))
        
        fig2 = px.pie(
        award_group_counts,
        names='award_class',
        values='count',
        title = "Distribution of Award Classes",
        color_discrete_sequence=oscars_colors,
            
        )

        st.plotly_chart(fig2, use_container_width=True)


top_cats = filtered_df['main_category'].value_counts().head(15).index
heat = (
        filtered_df[filtered_df['main_category'].isin(top_cats)]
            .groupby(['decade', 'main_category'])
            .size()
            .reset_index(name='count')
    )

with st.container(border=True):
    fig3 = px.density_heatmap(
            heat,
            x="decade",
            y="main_category",
            z="count",
            title="Nominations by Decade and Main Category",
            height=600,
            color_continuous_scale=oscars_colors,
            labels={
                "decade" : "Decade",
                "main_category" : "Main Category",
                "count" : "nominations"
            }
            
        )

    st.plotly_chart(fig3, use_container_width=True)
