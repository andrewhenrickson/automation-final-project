"""Build standardized Omnibus data from the master question codebook.
Run: python preprocessing.py --codebook data/master_codebook.csv --raw-dir data/raw --output data/master_data.csv
Requires pandas; Excel codebooks additionally require openpyxl.
"""
# Import command-line tools, CSV parsing, regular expressions, and pandas for tabular data.
import argparse
import csv
import re
from pathlib import Path
import pandas as pd

# Standardized variable names used to calculate comparable knowledge scores.
GENERAL = ['knowledge_pres_terms', 'knowledge_deficit', 'knowledge_senate_term',
           'knowledge_medicare', 'knowledge_spending']
OFFICES = ['knowledge_vp', 'knowledge_pm', 'knowledge_cj', 'knowledge_speaker']
# Order of the seven-point ideology scale: liberal (1) to conservative (7).
IDEOLOGY = ['extremely liberal', 'liberal', 'slightly liberal', 'moderate',
            'slightly conservative', 'conservative', 'extremely conservative']
# Translate survey response labels into consistent binary indicator column names.
RACE = {'white':'white', 'black or african american':'black', 'asian':'asian',
        'hispanic or latino':'hispanic', 'american indian or alaskan native':'native_american',
        'native hawaiian or pacific islander':'pacific_islander',
        'middle eastern or north african':'mena', 'other':'other',
        'another racial or ethnic group':'other'}
# Map gender response labels to standardized categories, including multiple selections.
GENDER = {'male':'male', 'female':'female', 'non-binary or third gender':'nonbinary',
          'non-binary / genderqueer':'nonbinary', 'other':'other',
          'none of the above. i identify myself as':'other'}
# Common nominal income brackets; these are not adjusted for inflation.
INCOME = ['Under $50,000', '$50,001 to $90,000', '$90,001 to $150,000',
          '$150,001 to $250,000', '$250,001 to $400,000', '$400,001 and above']


# Normalize capitalization and whitespace; convert missing values to empty strings.
def clean(value):
    return '' if pd.isna(value) else ' '.join(str(value).casefold().strip().split())


def grade_answer(response, correct_answer):
    """Case-insensitive OR matching, with word boundaries to avoid 2 matching 12."""
    # Split the codebook answer key into alternatives. Any one matching phrase earns a point.
    answers = [clean(a) for a in str(correct_answer).split(',') if clean(a)] if clean(correct_answer) else []
    # Do not score missing answers or missing keys as incorrect.
    if not answers or not clean(response):
        return pd.NA
    # Escape regex symbols and require word boundaries so 2 does not match 12.
    return int(any(re.search(r'(?<!\w)' + re.escape(a) + r'(?!\w)', clean(response)) for a in answers))


# Remove numeric label suffixes and harmonize alternative ideology wording.
def recode_ideology(value):
    v = re.sub(r'\s*\([1-7]\)$', '', clean(value)).replace('/progressive', '')
    if v in ('moderate; middle of the road', 'middle of the road'):
        v = 'moderate'
    # Convert the recognized label to its position on the 1–7 scale.
    return IDEOLOGY.index(v) + 1 if v in IDEOLOGY else pd.NA


# Collapse recognized party labels into the common party categories.
def recode_party(value):
    return {'democrat':'Democrat', 'republican':'Republican', 'independent':'Independent',
            'other party':'Other', 'other':'Other'}.get(clean(value), pd.NA)


# First try matching an existing income bracket; otherwise parse a numeric amount.
def recode_income(value):
    v = re.sub(r'\s*\([1-6]\)$', '', clean(value))
    labels = [clean(a) for a in INCOME]
    if v in labels:
        return labels.index(v) + 1
    # Only unambiguous numeric or k-suffixed amounts; do not guess ranges.
    v = v.replace('$', '').replace(',', '').strip()
    if not re.fullmatch(r'\d+(?:\.\d+)?\s*k?', v):
        return pd.NA
    # Convert shorthand such as 120k to dollars before assigning a bracket.
    amount = float(v.rstrip('k').strip()) * (1000 if v.endswith('k') else 1)
    if amount > 10_000_000:  # conservative outlier flag, not a verified ceiling
        return pd.NA
    # Count the thresholds exceeded to determine the bracket number.
    return 1 + sum(amount > b for b in [50000, 90000, 150000, 250000, 400000])


# Convert recognized organization membership responses to 1 or 0; leave ambiguity missing.
def recode_membership(value):
    v = clean(value)
    if not v:
        return pd.NA  # blank may mean skipped or no selection
    if v in ('no', 'none', 'none of the above', 'not a member'):
        return 0
    if v == 'yes' or any(t in v for t in ('democrat', 'republican', 'socialist', 'independent', 'students league', 'other organization', 'other:')):
        return 1
    return pd.NA


# Create a separate 0/1 column for each recognized race or gender category.
def indicators(series, lookup, prefix):
    # Split multi-select responses on commas; unknown labels make the response unclassified.
    def parse(v):
        parts = [clean(x) for x in str(v).split(',')] if clean(v) else []
        return {lookup[x] for x in parts} if parts and all(x in lookup for x in parts) else None
    # Apply the parser to every respondent and build the indicator columns.
    parsed = series.map(parse)
    return pd.DataFrame({prefix + '_' + cat: parsed.map(lambda x: pd.NA if x is None else int(cat in x))
                         for cat in sorted(set(lookup.values()))}, index=series.index)


# Construct the seven-point party scale using party, strength, and independent leaning.
def party_scale(row):
    party = row.get('party')
    if pd.isna(party):
        return pd.NA
    # Use the strength question corresponding to the respondent’s identified party.
    if party in ('Democrat', 'Republican'):
        strength = clean(row.get('dem_strength' if party == 'Democrat' else 'rep_strength'))
        # Check weak responses first: 'not very strong' contains 'strong'.
        if 'weak' in strength or 'not very strong' in strength:
            return 2 if party == 'Democrat' else 6
        if 'strong' in strength:
            return 1 if party == 'Democrat' else 7
    # Use the follow-up leaning question only for independents.
    if party == 'Independent':
        lean = clean(row.get('independent_lean'))
        if 'democrat' in lean: return 3
        if 'republican' in lean: return 5
        if lean == 'neither': return 4
    return pd.NA


# Read either an Excel Master Mapping sheet or a CSV and verify required columns.
def load_codebook(path, allow_proposed=False):
    path = Path(path)
    cb = pd.read_excel(path, sheet_name='Master Mapping') if path.suffix.lower() == '.xlsx' else pd.read_csv(path)
    # Normalize column names to avoid errors from capitalization or stray whitespace.
    cb.columns = cb.columns.str.strip().str.lower()
    # Check that the information needed to locate every question is available.
    required = {'survey','filename','year','semester','variable','question_id','column_index'}
    if required - set(cb):
        raise ValueError(f'Missing codebook columns: {required - set(cb)}')
    # Require the reviewed answer keys unless the explicit provisional testing flag is used.
    if 'correct_answer' not in cb:
        if allow_proposed and 'correct_answer_proposed' in cb:
            cb['correct_answer'] = cb['correct_answer_proposed']
        else:
            raise ValueError('Use your updated codebook with a correct_answer column. For testing only, pass --allow-proposed.')
    return cb


# Read the three Qualtrics header rows separately from respondent data.
def read_survey(path):
    # Preserve duplicate headers exactly; column indices are one-based in codebook.
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        headers, wording, metadata = next(reader), next(reader), next(reader)
        if not any('ImportId' in x for x in metadata):
            raise ValueError(f'{path}: expected three Qualtrics header rows')
        # Collect the actual response records after the metadata rows.
        rows = list(reader)
    # Stop if a malformed row would shift the question positions.
    if any(len(r) != len(headers) for r in rows):
        raise ValueError(f'{path}: inconsistent CSV row widths')
    # Use integer column positions rather than names to handle duplicate question IDs.
    data = pd.DataFrame(rows, columns=range(len(headers)))
    if 'Finished' not in headers:
        raise ValueError(f'{path}: Finished column missing')
    # Keep only completed responses and reset row indices for later alignment.
    data = data[data[headers.index('Finished')].map(clean).isin(['true','1','1.0'])].reset_index(drop=True)
    return headers, data


# Main reusable pipeline: rebuild the combined respondent dataset from the saved mappings.
def preprocess(codebook_path, raw_dir, allow_proposed=False):
    cb = load_codebook(codebook_path, allow_proposed)
    # Alternate surveys may overlap the main samples. Do not silently pool them.
    cb = cb[~cb.survey.astype(str).str.contains('alternate', case=False)]
    # Collect one processed table per survey and a separate quality-control log.
    results, audit = [], []
    # Process all question mappings for one source file together.
    for filename, group in cb.groupby('filename', sort=False):
        # Read survey-level metadata and verify that it is consistent across mappings.
        info = group.iloc[0]
        if group[['survey','year','semester']].drop_duplicates().shape[0] != 1:
            raise ValueError(f'{filename}: inconsistent survey metadata')
        # Open the matching raw survey; no question numbers are hardcoded here.
        headers, raw = read_survey(Path(raw_dir) / filename)
        # Create a sortable semester date (April or October) and survey-specific row IDs.
        year = int(info.year)
        month = {'spring': 4, 'fall': 10}[clean(info.semester)]
        out = pd.DataFrame({'survey': info.survey, 'year': year, 'semester': info.semester,
                            'survey_period': f'{year}-{month:02d}-01',
                            'respondent_id': [f'{filename}:{i+1}' for i in range(len(raw))]})
        # Extract and standardize each question specified in the codebook.
        for _, q in group.iterrows():
            var = q.variable
            # Log unavailable mappings and skip them rather than inventing responses.
            if pd.isna(q.column_index):
                audit.append([filename,var,'unmapped',0]); continue
            # Convert the codebook’s one-based Excel position to Python’s zero-based index.
            idx = int(q.column_index) - 1
            # Verify the question ID at that position to catch outdated or shifted mappings.
            if not 0 <= idx < len(headers) or headers[idx].strip() != str(q.question_id).strip():
                raise ValueError(f'{filename}: header mismatch for {var} at column {idx+1}')
            # Reject duplicate mappings to the same standardized variable.
            if var in out:
                raise ValueError(f'{filename}: multiple mappings for {var}; resolve in codebook')
            # Treat whitespace-only responses as missing and retain the original answer for auditing.
            responses = raw[idx].replace(r'^\s*$', pd.NA, regex=True)
            out[var + '_raw'] = responses
            # Grade knowledge questions using the comma-separated answer key.
            if var.startswith('knowledge_'):
                answer_key = q.correct_answer
                # Also accept the phrase old people, as requested for Medicare.
                if var == 'knowledge_medicare':
                    answer_key = ', '.join(a for a in (clean(answer_key), 'old people') if a)
                # Apply the grading function to each respondent.
                out[var] = responses.map(lambda r: grade_answer(r, answer_key))
                # Record any missing answer key in the audit table.
                if not clean(q.correct_answer):
                    audit.append([filename,var,'missing answer key',int(responses.notna().sum())])
            # For non-knowledge questions, choose the relevant recoding function, if one exists.
            else:
                fn = {'ideology':recode_ideology,'party':recode_party,'income':recode_income,
                      'campus_org':recode_membership}.get(var)
                out[var] = responses.map(fn) if fn else responses
                # Expand demographic selections into binary columns without forcing one identity.
                if var in ('race','gender'):
                    out = out.join(indicators(responses, RACE if var=='race' else GENDER, var))
            # Count nonblank source answers that could not be converted to a cleaned value.
            audit.append([filename,var,'nonblank responses not coded',int((responses.notna() & out[var].isna()).sum())])
        # Build respondent-level partisan strength/leaning after all component questions are extracted.
        out['party_7pt'] = out.apply(party_scale, axis=1)
        # Calculate comparable knowledge totals only when every required item has a valid grade.
        for name, cols in [('knowledge_score',GENERAL),('officeholder_score',OFFICES)]:
            scores = out.reindex(columns=cols).apply(pd.to_numeric, errors='coerce')
            out[name] = scores.sum(axis=1,min_count=len(cols))
            # Track how many constituent items were actually graded.
            out[name+'_answered'] = scores.notna().sum(axis=1)
        # Combine general and officeholder scores; missing components propagate to the total.
        out['total_knowledge_score'] = out.knowledge_score + out.officeholder_score
        # Store the completed survey table for the final merge.
        results.append(out)
    if not results:
        raise ValueError('No eligible surveys in codebook')
    # Append all survey tables and sort chronologically; return the audit alongside the data.
    return (pd.concat(results,ignore_index=True).sort_values('survey_period',kind='stable'),
            pd.DataFrame(audit,columns=['filename','variable','issue','count']))


# Command-line entry point: configure paths, run preprocessing, and write the output CSVs.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codebook',default='part2/data/master_question_codebook.xlsx')
    parser.add_argument('--raw-dir',default='part2/data/cleaned_raw')
    parser.add_argument('--output',default='part2/data/master_data.csv')
    parser.add_argument('--allow-proposed',action='store_true',help='Testing only: use old provisional keys')
    # Read any path overrides supplied by the user in the terminal.
    args = parser.parse_args()
    # Rebuild from raw data rather than appending to an existing master file.
    data,audit = preprocess(args.codebook,args.raw_dir,args.allow_proposed)
    output = Path(args.output)
    # Create the output directory if needed, then save data and audit without pandas row indices.
    output.parent.mkdir(parents=True,exist_ok=True)
    data.to_csv(output,index=False)
    audit.to_csv(output.with_name('preprocessing_audit.csv'),index=False)
    print(f'Saved {len(data)} completed responses from {data.survey.nunique()} surveys to {output}')


# Run the CLI only when this file is executed directly, not when imported by another module.
if __name__ == '__main__':
    main()
