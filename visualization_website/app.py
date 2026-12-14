
import streamlit as st


# ======================================
# WEBSITE CONFIGURATION
# ======================================

st.set_page_config(
    page_title="Omnibus Data Workspace",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ======================================
# WEBSITE PAGES
# ======================================

home = st.Page(
    "Home.py",
    title="Home",
    default=True
)

clean_csvs = st.Page(
    "pages/3_CSV_Column_Cleaning.py",
    title="Clean CSVs"
)

view_csvs = st.Page(
    "pages/4_View_CSVs.py",
    title="View CSVs"
)

visualizations = st.Page(
    "pages/2_Visualizations.py",
    title="View Visualizations"
)


# ======================================
# TOP NAVIGATION
# ======================================

navigation = st.navigation(
    [
        home,
        clean_csvs,
        view_csvs,
        visualizations
    ],
    position="top"
)

navigation.run()
