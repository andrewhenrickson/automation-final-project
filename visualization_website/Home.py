
import streamlit as st


# ======================================
# PAGE HEADER
# ======================================

st.title("Welcome to Omnibus Analysis")

st.write("Select an option below to get started.")

st.divider()


# ======================================
# NAVIGATION CARDS
# ======================================

col1, col2, col3 = st.columns(3, gap="large")


# Clean CSVs
with col1:
    with st.container(border=True):

        st.header("Clean CSVs")

        st.write(
            "Import CSV files, remove unnecessary "
            "columns, and save cleaned datasets."
        )

        st.page_link(
            "pages/3_CSV_Column_Cleaning.py",
            label="Clean CSVs",
            icon=":material/edit_document:",
            use_container_width=True
        )


# View CSVs
with col2:
    with st.container(border=True):

        st.header("View CSVs")

        st.write(
            "Browse, inspect, and download "
            "previously saved datasets."
        )

        st.page_link(
            "pages/4_View_CSVs.py",
            label="View CSVs",
            icon=":material/table_view:",
            use_container_width=True
        )


# View Visualizations
with col3:
    with st.container(border=True):

        st.header("View Visualizations")

        st.write(
            "Explore interactive charts and "
            "analyze your datasets."
        )

        st.page_link(
            "pages/2_Visualizations.py",
            label="View Visualizations",
            icon=":material/bar_chart:",
            use_container_width=True
        )
