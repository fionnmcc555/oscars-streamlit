import streamlit as st
import pandas as pd
import plotly.express as px
import altair as alt 

# page configuration
st.set_page_config(
    page_title= "Oscars Demographics",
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

# load data for slider range
demographics_df = pd.read_csv('data/clean_oscars_demographics.csv')
demographics_df['award_year'] = pd.to_numeric(demographics_df['award_year'], errors='coerce')

# enable dark theme 
alt.themes.enable("dark")

# (title will be set after the sidebar time filter below)

# load data
main_df = pd.read_csv('data/clean_oscars.csv')
# keep award_year numeric for plotting; also add decade
main_df['award_year'] = pd.to_numeric(main_df['award_year'], errors='coerce')
main_df['decade'] = (main_df['award_year'] // 10) * 10
# ensure types for demographics_df
if 'decade' not in demographics_df.columns:
    demographics_df['decade'] = (demographics_df['award_year'] // 10) * 10
    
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

# filtered demographics for the selected year range
filtered_demo = demographics_df[demographics_df['award_year'].between(*year_range)].copy()

 # dynamic title 
st.title(f"⭐ Oscar Nominees by Demographics ({year_range[0]} – {year_range[1]})")

metric_cols = st.columns(5)
with metric_cols[0]:
    percent_female = (filtered_demo[filtered_demo['gender']=="Female"].shape[0] / max(len(filtered_demo), 1)) * 100
    st.metric(
        label = "Female Nominees",
        value=f"{percent_female:.2f}%",
        border= True
    )

with metric_cols[1]:
    percent_poc = (filtered_demo[filtered_demo['race_ethnicity'] != "White"].shape[0] / max(len(filtered_demo), 1)) * 100
    st.metric(
        label = "POC Nominees",
        value=f"{percent_poc:.2f}%",
        border= True
    )

with metric_cols[2]:
    percent_lgbt = (filtered_demo[~filtered_demo['sexual_orientation'].isin(["Straight", "N/A"])].shape[0] / max(len(filtered_demo), 1)) * 100
    st.metric(
        label = "LGBTQ+ Nominees",
        value=f"{percent_lgbt:.2f}%",
        border= True
    )

# I had to use AI to help me understand how to safely normalise the religion column and compute the percentage of religious nominees.
with metric_cols[3]:
    rel = (
        filtered_demo["religion"]             
        .fillna("n/a")                           
        .astype(str)                             
        .str.strip()                             
        .str.lower()                             
    )

   
    non_religious = {
        "n/a", "na", "none", "unknown", "prefer not to say", "",
        "atheist", "agnostic", "no religion", "not religious"
    }

    
    percent_religious = (~rel.isin(non_religious)).mean() * 100

    st.metric(
        label="Religious Nominees",
        value=f"{percent_religious:.2f}%",
        border= True
    )
    
with metric_cols[4]:
    birthplace_counts = filtered_demo["birth_place"].nunique()
    st.metric(
        label= "Unique Birth Places",
        value=f"{birthplace_counts}",
        border=True
    )

# visualisations 

st.subheader("Key Insights", divider="grey")

# colour_scheme
oscars_colours = [
    "#FFD700",  
    "#444444",  
    "#FFE55C",  
    "#B87333",  
    "#AAAAAA",  
    "#C0A000",  
    "#FFFFFF",  
    "#DAA520",  
    "#777777",  
    "#E5C100",  
    "#999966", 
    "#D4AF37",  
]

visual_cols = st.columns(2, gap="small")

# director df for director visualisation
director_df = filtered_demo[filtered_demo["main_category"]== "Best Director"]
gender_directors = (director_df.groupby(['gender', "decade"])).size().reset_index(name='count')
with visual_cols[0]:
    with st.container(border=True):
        total_gender = gender_directors.groupby('gender')['count'].sum().reset_index()

        fig_donut = px.pie(
            total_gender,
            names="gender",
            values="count",
            hole=0.5,
            title="Overall Director Nominations by Gender",
            color_discrete_sequence=oscars_colours,
        )
        st.plotly_chart(fig_donut, use_container_width=True)
        
with visual_cols[1]:
    with st.container(border=True):
        
        race_over_time = (
            filtered_demo.groupby(["decade", "race_ethnicity"])
            .size().reset_index(name="count")
        )

        fig_race_bar = px.bar(
            race_over_time,
            x="decade", y="count", color="race_ethnicity",
            title="Nominee Race/Ethnicity Over Time",
            labels={"count": "Number of Nominees", "decade": "Decade", "race_ethnicity": "Race Or Ethnicity"},
            barmode="stack",  
            color_discrete_sequence=oscars_colours
        )
        st.plotly_chart(fig_race_bar, use_container_width=True)


with st.container(border=True):
    
    df_sexuality = filtered_demo.copy()
    df_sexuality["orientation_group"] = df_sexuality["sexual_orientation"].apply(
        lambda x: "LGBTQ+" if x not in ["Straight", "N/A"] else "Straight"
    )

    lgbt_over_time = (
        df_sexuality.groupby(["decade", "orientation_group"])
        .size().reset_index(name="count")
    )

    fig_lgbt = px.line(
        lgbt_over_time,
        x="decade", y="count", color="orientation_group",
        markers=True,
        title="LGBTQ+ Representation Over Time",
        color_discrete_sequence=oscars_colours,
        labels={"decade": "Decade", "count": "Number of Nominees", "orientation_group": "Sexual Orientation"}

    )
    st.plotly_chart(fig_lgbt, use_container_width=True)