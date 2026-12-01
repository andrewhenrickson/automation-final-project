"""Omnibus plots. Run: python visualizations.py ideology (or --help).
All functions accept a DataFrame, return a Matplotlib Figure, and optionally show it.
Use period='survey_period' to keep spring and fall separate instead of pooling years.
"""
# Import tools for command-line arguments, data summaries, plotting, and legends.
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Keep ideology labels and colors in the same left-to-right order as codes 1–7.
IDEOLOGY = ['Extremely liberal', 'Liberal', 'Slightly liberal', 'Moderate',
            'Slightly conservative', 'Conservative', 'Extremely conservative']
IDEOLOGY_COLORS = ['#17468b', '#4785c5', '#a5c9e9', '#b8b8b8', '#eab0ad', '#d56863', '#a62c32']
# Assign consistent colors to each party across the dashboard.
PARTY_COLORS = {'Democrat': '#2266aa', 'Independent': '#777777', 'Republican': '#bc3838'}
# Map standardized knowledge columns to human-readable chart labels.
GENERAL = {'knowledge_pres_terms': 'Presidential term limits',
           'knowledge_deficit': 'Federal deficit',
           'knowledge_senate_term': 'Senate term length',
           'knowledge_medicare': 'Medicare',
           'knowledge_spending': 'Federal spending'}
OFFICES = {'knowledge_vp': 'Vice president', 'knowledge_pm': 'UK prime minister',
           'knowledge_cj': 'Chief justice', 'knowledge_speaker': 'Speaker of the House'}


# Load the cleaned respondent-level CSV produced by preprocessing.py.
def load_data(path='data/master_data.csv'):
    return pd.read_csv(path)


# Prepare a copy of the data and determine the chronological plotting periods.
def _prepare(data, period):
    if period not in ('year', 'survey_period'):
        raise ValueError("period must be 'year' or 'survey_period'")
    if period not in data:
        raise ValueError(f'Missing {period} column in master data')
    df = data.copy()
    # Use numeric years or actual semester dates depending on the grouping option.
    if period == 'year':
        df['_period'] = pd.to_numeric(df[period], errors='raise')
    else:
        df['_period'] = pd.to_datetime(df[period], errors='raise')
    # Exclude rows without a usable period and sort the observed periods.
    df = df.dropna(subset=['_period'])
    if df.empty:
        raise ValueError('No survey periods found')
    return df, pd.Index(df['_period'].unique()).sort_values()


# Convert internal year/date values into readable axis labels.
def _label(value, period):
    if period == 'year':
        return str(int(value))
    return f"{'Spring' if value.month <= 6 else 'Fall'} {value.year}"


# Restrict a numeric variable to valid codes, treating other values as missing.
def _numeric(df, name, allowed):
    # Missing question columns are unavailable, never zero.
    series = pd.to_numeric(df.get(name, pd.Series(np.nan, index=df.index)), errors='coerce')
    return series.where(series.isin(allowed))


# Return the Figure so Streamlit or another caller can display it later.
def _finish(fig, show):
    if show:
        # plt.show() blocks a standalone script until the plot window is closed.
        plt.show()
    return fig


# Apply consistent time-axis ticks, labels, and grid styling to line plots.
def _time_axis(ax, periods, period):
    ax.set_xticks(periods, [_label(p, period) for p in periods], rotation=45, ha='right')
    ax.grid(axis='y', alpha=.2)
    ax.set_axisbelow(True)
    ax.set_xlabel('Survey year' if period == 'year' else 'Survey semester')


# Add a small methodological note below the chart.
def _note(fig, text):
    fig.text(.02, .015, text, fontsize=8, color='#555555', wrap=True)


def plot_ideology(data, period='year', show=True):
    """100% stacked horizontal bars, ordered from extremely liberal to conservative."""
    # Prepare valid ideology codes and count each category within each period.
    df, periods = _prepare(data, period)
    df['_value'] = _numeric(df, 'ideology', range(1, 8))
    counts = pd.crosstab(df['_period'], df['_value']).reindex(index=periods, columns=range(1, 8), fill_value=0)
    # Divide by valid ideology responses, not all survey respondents.
    n = counts.sum(axis=1)
    pct = counts.div(n.replace(0, np.nan), axis=0).mul(100)
    # Increase figure height as more survey periods are added.
    fig, ax = plt.subplots(figsize=(11, max(4.5, len(periods)*.42+2.5)))
    y = np.arange(len(periods))
    # Track the accumulated width so each segment starts where the previous one ends.
    left = np.zeros(len(periods))
    # Draw the seven categories in ideological order, labeling larger segments.
    for code, label, color in zip(range(1, 8), IDEOLOGY, IDEOLOGY_COLORS):
        values = pct[code].fillna(0).to_numpy(dtype=float)
        ax.barh(y, values, left=left, color=color, label=label, height=.75)
        for i, value in enumerate(values):
            if value >= 8:
                ax.text(left[i]+value/2, i, f'{value:.0f}%', ha='center', va='center', fontsize=8,
                        color='white' if code in (1, 7) else '#222222')
        left += values
    # Display the valid sample size and identify periods without usable responses.
    ax.set_yticks(y, [f'{_label(p, period)} (n={n.loc[p]})' for p in periods])
    for i, p in enumerate(periods):
        if n.loc[p] == 0:
            ax.text(50, i, 'No valid responses', ha='center', va='center', fontsize=9)
    # Put the earliest period at the top of the horizontal chart.
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel='Percentage of valid ideology responses', title='Political ideology over time')
    # Place the category legend below the plotting area.
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.12), ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, 1))
    _note(fig, 'Missing and unrecognized ideology responses are excluded; same-year surveys are pooled when grouping by year.')
    return _finish(fig, show)


# Classify partisan strength from the most informative available columns.
def _strength(df):
    """Use new partisanship labels if available, otherwise derive from raw strength."""
    # Default to unspecified rather than assuming missing strength is weak.
    strength = pd.Series('Unspecified', index=df.index)
    for party, col, codes in [('Democrat', 'dem_strength', (1, 2)), ('Republican', 'rep_strength', (7, 6))]:
        mask = df['party'].eq(party)
        # Prefer the categorical partisanship variable when it is present.
        if 'partisanship' in df:
            raw = df['partisanship'].fillna('').astype(str).str.lower()
        # Otherwise use the party-specific strength response if available.
        elif col in df or col+'_raw' in df:
            raw = df.get(col, df.get(col+'_raw')).fillna('').astype(str).str.lower()
        else:
            # Fall back to the numeric seven-point party scale.
            scale = _numeric(df, 'party_7pt', range(1, 8))
            strength.loc[mask & scale.eq(codes[0])] = 'Strong'
            strength.loc[mask & scale.eq(codes[1])] = 'Weak'
            continue
        # Check weak phrases first so “not so strong” is not classified as strong.
        weak = raw.str.contains(r'weak|not\s+(?:very\s+|so\s+)?strong', regex=True)
        strong = raw.str.contains('strong', regex=False) & ~weak
        strength.loc[mask & weak] = 'Weak'
        strength.loc[mask & strong] = 'Strong'
    return strength


# Plot total party shares and subdivide Democratic and Republican shares by strength.
def plot_partisanship(data, period='year', show=True):
    """Three party-share lines. Shading partitions each partisan share by strength."""
    df, periods = _prepare(data, period)
    if 'party' not in df:
        raise ValueError('The master data needs a party column')
    df['_strength'] = _strength(df)
    # Use all valid party identifiers in the denominator, including Other.
    df = df[df['party'].isin(['Democrat', 'Republican', 'Independent', 'Other'])].copy()
    n = df.groupby('_period').size().reindex(periods, fill_value=0).replace(0, np.nan)
    fig, ax = plt.subplots(figsize=(11, 6))
    # Calculate each party’s total share using the same denominator.
    for party, color in PARTY_COLORS.items():
        subset = df[df['party'].eq(party)]
        total = subset.groupby('_period').size().reindex(periods, fill_value=0).div(n).mul(100)
        # Calculate strong and weak shares of all valid party respondents.
        if party != 'Independent':
            strong = subset[subset['_strength'].eq('Strong')].groupby('_period').size().reindex(periods, fill_value=0).div(n).mul(100)
            weak = subset[subset['_strength'].eq('Weak')].groupby('_period').size().reindex(periods, fill_value=0).div(n).mul(100)
            # Strong is the darkest area immediately under the party's total line.
            # Weak is next; remaining (unknown strength) is nearest zero.
            # Subtract both known strength groups to obtain unspecified strength.
            bottom = total - strong - weak
            ax.fill_between(periods, 0, bottom.to_numpy(dtype=float), color=color, alpha=.06)
            ax.fill_between(periods, bottom.to_numpy(dtype=float), (bottom+weak).to_numpy(dtype=float), color=color, alpha=.14)
            ax.fill_between(periods, (total-strong).to_numpy(dtype=float), total.to_numpy(dtype=float), color=color, alpha=.30)
        # Draw the party total line above the shading for visibility.
        ax.plot(periods, total.to_numpy(dtype=float), color=color, marker='o', linewidth=2, label=party, zorder=5)
    _time_axis(ax, periods, period)
    ax.set(ylim=(0,100), ylabel='Percentage of valid party responses', title='Party identification and partisan strength')
    # Use separate legends for party colors and strength shading.
    party_legend = ax.legend(loc='upper left', frameon=False)
    ax.add_artist(party_legend)
    ax.legend(handles=[Patch(facecolor='#555555', alpha=a, label=l) for a,l in [( .30,'Strong'),(.14,'Not so strong'),(.06,'Strength unspecified')]], loc='upper right', frameon=False, title='Blue/red shading')
    fig.tight_layout(rect=(0,.07,1,1))
    _note(fig, 'Other party identifiers are included in the denominator but not plotted. Blue/red shaded areas may overlap; each is a share of all valid party responses.')
    return _finish(fig, show)


# Plot the average number of general knowledge questions answered correctly.
def plot_knowledge(data, period='year', show=True):
    """Mean correct out of the five common items, complete cases only."""
    df, periods = _prepare(data, period)
    # Recalculate from item scores to enforce a common five-question denominator.
    scores = pd.DataFrame({name: _numeric(df, name, [0,1]) for name in GENERAL})
    df['_score'] = scores.sum(axis=1, min_count=len(GENERAL))
    # Compute the mean and valid sample size for each survey period.
    means = df.groupby('_period')['_score'].mean().reindex(periods)
    n = df.groupby('_period')['_score'].count().reindex(periods, fill_value=0)
    fig, ax = plt.subplots(figsize=(10,5))
    ax.plot(periods, means.to_numpy(dtype=float), color='#246c9a', marker='o', linewidth=2)
    # Annotate observed means; missing observations are not labeled.
    for p, value in means.dropna().items():
        ax.annotate(f'{value:.2f}', (p,value), xytext=(0,9), textcoords='offset points', ha='center', fontsize=9)
    _time_axis(ax, periods, period)
    # Keep the score axis fixed at zero to five for comparisons across time.
    ax.set(ylim=(0,5), yticks=range(6), ylabel='Mean number correct (out of 5)', title='General political knowledge over time')
    ax.set_xticklabels([f'{_label(p,period)}\nn={n.loc[p]}' for p in periods], rotation=45, ha='right')
    fig.tight_layout(rect=(0,.05,1,1))
    _note(fig, 'Only respondents with valid grades on all five general knowledge questions contribute. Unavailable years remain missing.')
    return _finish(fig, show)


# Display item-level correctness rates as a heatmap.
def plot_knowledge_heatmap(data, period='year', show=True):
    """Percent correct by question and period; missing cells shown in gray."""
    df, periods = _prepare(data, period)
    # Create a numeric table of binary grades for the five knowledge items.
    scores = pd.DataFrame({name: _numeric(df, name, [0,1]) for name in GENERAL})
    # Calculate item-specific means and counts; transpose so questions are rows.
    means = scores.groupby(df['_period']).mean().reindex(periods).T.mul(100)
    n = scores.groupby(df['_period']).count().reindex(periods, fill_value=0).T
    fig, ax = plt.subplots(figsize=(max(9, len(periods)*.8+3),4.8))
    # Use a common 0–100 color scale and gray for missing cells.
    cmap = plt.get_cmap('Greens').copy()
    cmap.set_bad('#e2e2e2')
    image = ax.imshow(np.ma.masked_invalid(means.to_numpy(dtype=float)), aspect='auto', cmap=cmap, vmin=0, vmax=100)
    ax.set_xticks(range(len(periods)), [_label(p, period) for p in periods], rotation=45, ha='right')
    ax.set_yticks(range(len(GENERAL)), list(GENERAL.values()))
    # Annotate each available cell with its percent correct and valid sample size.
    for i in range(len(GENERAL)):
        for j in range(len(periods)):
            value = means.iloc[i,j]
            ax.text(j,i,'—' if pd.isna(value) else f'{value:.0f}%\n(n={n.iloc[i,j]})', ha='center', va='center', fontsize=8, color='white' if pd.notna(value) and value>=65 else '#222222')
    fig.colorbar(image, ax=ax, label='Percent correct')
    ax.set_title('Political knowledge by individual question')
    fig.tight_layout(rect=(0,.05,1,1))
    _note(fig, 'Each cell uses respondents with valid grades for that item. Gray cells indicate no graded answers, not zero percent correct.')
    return _finish(fig, show)


# Create a two-by-two grid of officeholder knowledge plots.
def plot_officeholder_knowledge(data, period='year', show=True):
    """Four small multiples with common 0–100% scale."""
    df, periods = _prepare(data, period)
    # Share axes so the four government positions are directly comparable.
    fig, axes = plt.subplots(2,2, figsize=(12,8), sharey=True, sharex=True)
    # For each office, calculate the percentage correct among valid graded responses.
    for ax, (name, label) in zip(axes.flat, OFFICES.items()):
        scores = _numeric(df, name, [0,1])
        means = scores.groupby(df['_period']).mean().reindex(periods).mul(100)
        n = scores.groupby(df['_period']).count().reindex(periods, fill_value=0)
        ax.plot(periods, means.to_numpy(dtype=float), color='#246c9a', marker='o', linewidth=2)
        # Label available points and keep missing grades out of the averages.
        for p, value in means.dropna().items():
            ax.annotate(f'{value:.0f}%', (p,value), xytext=(0,7 if value<90 else -13), textcoords='offset points', ha='center', fontsize=8)
        _time_axis(ax, periods, period)
        ax.set_title(label)
        # Use the same fixed 0–100 percent axis for every office.
        ax.set(ylim=(0,100), yticks=[0,25,50,75,100], ylabel='Percent correct')
        ax.set_xticklabels([_label(p, period) for p in periods], rotation=45, ha='right')
        if means.isna().all():
            ax.text(.5,.5,'No graded responses', transform=ax.transAxes, ha='center')
    fig.suptitle('Knowledge of political officeholders over time', fontsize=15)
    fig.tight_layout(rect=(0,.05,1,.96))
    _note(fig, 'Each office uses its own valid graded responses. Missing observations break lines; the officeholder being tested may change over time.')
    return _finish(fig, show)


# Register command-line plot names and their corresponding Python functions.
PLOTS = {'ideology': plot_ideology, 'partisanship': plot_partisanship,
         'knowledge': plot_knowledge, 'heatmap': plot_knowledge_heatmap,
         'officeholders': plot_officeholder_knowledge}


# Command-line entry point: choose a plot, grouping period, and optional save directory.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plot', choices=list(PLOTS)+['all'])
    parser.add_argument("--data", default="data/master_data.csv")
    parser.add_argument('--period', choices=['year','survey_period'], default='year')
    parser.add_argument('--save-dir', help='Save PNGs instead of opening plot windows')
    args = parser.parse_args()
    # Load the master dataset once for all requested graphs.
    data = load_data(args.data)
    names = list(PLOTS) if args.plot == 'all' else [args.plot]
    # Build each figure without opening its own window immediately.
    for name in names:
        fig = PLOTS[name](data, period=args.period, show=False)
        # If saving is requested, create the folder, export the PNG, and close the figure.
        if args.save_dir:
            folder = Path(args.save_dir)
            folder.mkdir(parents=True, exist_ok=True)
            fig.savefig(folder / f'{name}.png', dpi=180, bbox_inches='tight')
            plt.close(fig)
    # Otherwise display the figures together; execution resumes when windows are closed.
    if not args.save_dir:
        plt.show()


# Run the command-line interface only when the script is executed directly.
if __name__ == '__main__':
    main()
