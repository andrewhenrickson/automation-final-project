"""Display the original Omnibus plots using the saved master CSV."""
from pathlib import Path
import io

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from processing.visualizations import PLOTS, load_data

MASTER_CSV = Path(__file__).resolve().parents[1] / 'data' / 'master.csv'

PLOT_LABELS = {
    'ideology': 'Political ideology over time',
    'partisanship': 'Party identification and partisan strength',
    'knowledge': 'General political knowledge',
    'heatmap': 'Political knowledge by question',
    'officeholders': 'Knowledge of political officeholders',
}

@st.cache_data(show_spinner=False)
def load_master(path, modified_time, size):
    return load_data(path)


def main():
    st.title('Visualizations')
    st.write('Explore political ideology, partisanship, and political knowledge using the standardized master dataset.')
    if st.button('Return Home'):
        st.switch_page('Home.py')

    if not MASTER_CSV.is_file():
        st.info('No master CSV found. Build the master dataset on the View CSVs page first.')
        st.page_link('pages/4_View_CSVs.py', label='View CSVs / Build Master CSV')
        return

    if st.button('Refresh master data'):
        load_master.clear()

    try:
        stat = MASTER_CSV.stat()
        data = load_master(MASTER_CSV, stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError, UnicodeError) as exc:
        st.error(f'Could not load master CSV: {exc}')
        return

    st.caption('Source: data/master.csv. Rebuilding the master dataset automatically refreshes the cached data on the next page run.')
    if data.empty:
        st.warning('The master CSV contains no responses.')
        return

    periods = [p for p in ('year', 'survey_period') if p in data.columns]
    if not periods:
        st.error('The master CSV needs a year or survey_period column.')
        return

    a, b, c = st.columns(3)
    a.metric('Respondents', f'{len(data):,}')
    b.metric('Surveys', data['survey'].nunique() if 'survey' in data else '—')
    c.metric('Years', data['year'].nunique() if 'year' in data else '—')

    st.subheader('Visualization settings')
    period = st.radio('Group by', periods, horizontal=True,
                      format_func=lambda p: 'Year (pool spring and fall)' if p == 'year' else 'Semester (spring and fall separately)')
    filtered = data.copy()
    if 'year' in data:
        years = sorted(data['year'].dropna().unique().tolist())
        selected_years = st.multiselect('Survey years', years, default=years)
        filtered = filtered[filtered['year'].isin(selected_years)]
    if 'semester' in data:
        semesters = sorted(data['semester'].dropna().unique().tolist())
        selected_semesters = st.multiselect('Semesters', semesters, default=semesters)
        filtered = filtered[filtered['semester'].isin(selected_semesters)]
    if filtered.empty:
        st.warning('No responses match the selected filters.')
        return
    st.caption(f'{len(filtered):,} respondents match the filters. Each chart applies its original valid-response and missing-data rules.')

    selected = st.multiselect('Charts to display', list(PLOT_LABELS),
                              default=list(PLOT_LABELS), format_func=PLOT_LABELS.get)
    if not selected:
        st.info('Select at least one chart.')
        return

    for name in selected:
        st.divider()
        st.subheader(PLOT_LABELS[name])
        fig = None
        try:
            fig = PLOTS[name](filtered, period=period, show=False)
            st.pyplot(fig, clear_figure=False)
            buffer = io.BytesIO()
            fig.savefig(buffer, format='png', dpi=180, bbox_inches='tight')
            st.download_button('Download chart (PNG)', data=buffer.getvalue(),
                               file_name=f'{name}_{period}.png', mime='image/png',
                               key=f'plot_download_{name}')
        except (ValueError, TypeError, KeyError) as exc:
            st.warning(f'This chart could not be generated: {exc}')
        finally:
            if fig is not None:
                plt.close(fig)


main()
