import streamlit as st
import pandas as pd
import altair as alt 

# page configuration
st.set_page_config(
    page_title= "Oscars Data Dashboard",
    page_icon=":trophy:",
    layout="wide",
    initial_sidebar_state="expanded"
)
 # add sidebar
st.sidebar.image("https://images.ctfassets.net/mqgaq446dh9d/7DL6EKAktKOXcsYg9zUCfh/016ec24a47782481568467e9c7579179/Oscars_-_Secondary_Logo.jpeg?w=3840&q=80&fm=jpg", width=300)

# enable dark theme
alt.themes.enable("dark")

# title 
st.title("🥇 The Oscars LeaderBoard")
st.caption("Take a look at the top nominees and winners of the Oscars over the years. This leaderboard showcases the most nominated and awarded individuals in Oscar history.")
st.subheader("LeaderBoard Options", divider='grey')

# load data
main_df = pd.read_csv('data/clean_oscars.csv')
main_df['award_year'] = pd.to_numeric(main_df['award_year'], errors='coerce')
main_df['decade'] = (main_df['award_year'] // 10) * 10
demographics_df = pd.read_csv('data/clean_oscars_demographics.csv')

# leaderboard type button 
leaderboard_type = st.radio("Leaderboard type", ["People", "Films"], horizontal=True)

# nomination/ win button
count_type = st.radio("Count type", ["Nominations", "Wins"], horizontal=True)

# filter dropdown for main category
cats = ["All"] + sorted(main_df["main_category"].dropna().unique().tolist())
sel_cat = st.selectbox("Main Category", cats, index=0)

top_n = st.slider("Top #", 5, 50, 20)

df = main_df.copy()

# win filter
if count_type == "Wins":
    df = df[df["winner"] == True]

label = "Wins" if count_type == "Wins" else "Nominations"


# people Leaderboard

if leaderboard_type == "People":
    # here i chose only relevant categories for people
    PERSON_CATS = {
        "Best Actor", "Best Actress",
        "Best Supporting Actor", "Best Supporting Actress",
        "Best Director", "Best Original Screenplay", "Best Adapted Screenplay"
    }
    df = df[df["main_category"].isin(PERSON_CATS)]

    if sel_cat != "All":
        df = df[df["main_category"] == sel_cat]

    leader_people = (
        df.groupby("name", as_index=False)
          .size()
          .rename(columns={"size": "count"})
          .sort_values("count", ascending=False)
          .head(top_n)
    )
    leader_people.insert(0, "Rank", range(1, len(leader_people) + 1))
    leader_people = leader_people.rename(columns={"name": "Person", "count": label})

    st.subheader("🎭 Top People")
    st.dataframe(leader_people, use_container_width=True)

# films Leaderboard

else:
    if sel_cat != "All":
        df = df[df["main_category"] == sel_cat]

    leader_films = (
        df.groupby("film", as_index=False)
          .size()
          .rename(columns={"size": "count"})
          .sort_values("count", ascending=False)
          .head(top_n)
    )
    leader_films.insert(0, "Rank", range(1, len(leader_films) + 1))
    leader_films = leader_films.rename(columns={"film": "Film", "count": label})

    st.subheader("🎬 Top Films")
    st.dataframe(leader_films, use_container_width=True)
   
# option to search for person or film to see how many awards they have won 
# used gen AI to help guide me through this part of the code
st.subheader("🔎 Search nominees or films", divider='grey')

# search bar 
search_type = st.radio("Search for", ["Person", "Film"], horizontal=True)
query = st.text_input(f"Type a {search_type.lower()} name…", placeholder=f"e.g. Meryl Streep" if search_type=="Person" else "e.g. La La Land")

# function to show table for summary of nominations and wins
def show_summary_block(title, nominations, wins):
    c1, c2 = st.columns(2)
    with c1: st.metric(f"{title} — Nominations", int(nominations))
    with c2: st.metric(f"{title} — Wins", int(wins))

if query:
    # case-insensitive match
    if search_type == "Person":
        matches = main_df[main_df["name"].str.contains(query, case=False, na=False)]
        unique_hits = matches["name"].dropna().unique()

        if len(unique_hits) == 0:
            st.info("No matching person found.")
        else:
            # if there is multiple people, let user pick the exact one
            picked = st.selectbox("Select person", sorted(unique_hits), index=0) if len(unique_hits) > 1 else unique_hits[0]
            person_df = matches[matches["name"] == picked]

            # summary metrics
            nominations = person_df.shape[0]
            wins = int(person_df["winner"].sum())
            show_summary_block(picked, nominations, wins)

            details = (person_df
                       .sort_values(["award_year", "main_category"])
                       [["award_year","film","main_category","winner"]]
                       .rename(columns={
                           "award_year":"Year",
                           "film":"Film",
                           "main_category":"Category",
                           "winner":"Won"
                       }))
            st.dataframe(details, use_container_width=True, hide_index=True)


    else: 
        matches = main_df[main_df["film"].str.contains(query, case=False, na=False)]
        unique_hits = matches["film"].dropna().unique()

        if len(unique_hits) == 0:
            st.info("No matching film found.")
        else:
            picked = st.selectbox("Select film", sorted(unique_hits), index=0) if len(unique_hits) > 1 else unique_hits[0]
            film_df = matches[matches["film"] == picked]

            nominations = film_df.shape[0]
            wins = int(film_df["winner"].sum())
            show_summary_block(picked, nominations, wins)

            # Details table
            details = (film_df
                       .sort_values(["award_year","main_category"])
                       [["award_year","main_category","name","winner"]]
                       .rename(columns={
                           "award_year":"Year",
                           "main_category":"Category",
                           "name":"Nominee",
                           "winner":"Won"
                       }))
            st.dataframe(details, use_container_width=True, hide_index=True)


