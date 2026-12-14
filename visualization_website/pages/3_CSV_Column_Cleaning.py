"""Remove CSV columns by position, preserving every record and retained value."""
import csv
import hashlib
import io
import json
import re
import threading
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
SAVE_DIR = BASE_DIR / 'data' / 'cleaned_csvs'
MANIFEST_PATH = BASE_DIR / 'data' / 'dataset_manifest.json'


# --- CSV processing (no pandas transformations) -----------------------------

def read_records(raw, encoding, delimiter):
    text = raw.decode(encoding)
    records = list(csv.reader(io.StringIO(text, newline=''),
                              delimiter=delimiter, strict=True))
    if not records or not records[0]:
        raise ValueError('The CSV has no header.')
    width = len(records[0])
    for number, row in enumerate(records[1:], 2):
        if row and len(row) != width:
            raise ValueError(f'CSV record {number} has {len(row)} fields; expected {width}. Check the delimiter or source file.')
    return records


def remove_columns(records, removed):
    removed = set(removed)
    keep = [i for i in range(len(records[0])) if i not in removed]
    if not keep:
        raise ValueError('Keep at least one column.')
    # Blank records stay blank; all other records are projected by position.
    result = [[row[i] for i in keep] if row else [] for row in records]
    assert len(result) == len(records)
    assert result[0] == [records[0][i] for i in keep]
    return result, keep


def encode_records(records, encoding, delimiter, line_ending):
    buffer = io.StringIO(newline='')
    writer = csv.writer(buffer, delimiter=delimiter, lineterminator=line_ending)
    writer.writerows(records)
    return buffer.getvalue().encode(encoding)


def recommend_positions(filename, width):
    count = 37 if 'GOVT' in filename.upper() else 17
    # Never recommend deleting every column of a short survey.
    return list(range(count)) if width > count else []


def naming_info(filename, records):
    name = re.sub(r'[_-]+', ' ', Path(filename).stem)
    match = re.search(r'\bfall\s*(19\d{2}|20\d{2}|\d{2})\b', name, re.I)
    if not match:
        match = re.search(r'\bF(\d{2})\b', name, re.I)
    if match:
        year = int(match.group(1))
        year = year + 2000 if year < 100 else year
        return f'omnibus_fall_{year}', year
    positions = [i for i, h in enumerate(records[0]) if h.strip().casefold() == 'startdate']
    if len(positions) != 1:
        raise ValueError('Expected one StartDate column for year-based naming.')
    years = Counter()
    for row in records[1:]:
        if row:
            match = re.search(r'(?<!\d)(?:19|20)\d{2}(?!\d)', row[positions[0]])
            if match:
                years[int(match.group())] += 1
    if not years:
        raise ValueError('No identifiable year in StartDate.')
    year = min(years, key=lambda y: (-years[y], y))
    return f'omnibus_{year}', year


def metadata_info(records):
    metadata_rows = 2 if len(records) >= 3 and any('importid' in v.casefold() for v in records[2]) else 0
    finished = [i for i, h in enumerate(records[0]) if h.strip().casefold() == 'finished']
    completed = None
    if len(finished) == 1:
        completed = [i for i, row in enumerate(records[1 + metadata_rows:])
                     if row and row[finished[0]].strip().casefold() in {'true', '1', '1.0'}]
    return metadata_rows, completed


@st.cache_resource
def storage_lock():
    return threading.RLock()


def save_dataset(filename, raw, records, cleaned, keep, payload, encoding, delimiter):
    stem, year = naming_info(filename, records)
    metadata_rows, completed = metadata_info(records)
    # Pandas is used ONLY to determine the names the existing master reader
    # will assign to duplicate/empty headers. The output CSV is not rewritten.
    parsed_headers = pd.read_csv(io.BytesIO(payload), encoding=encoding,
                                 sep=delimiter, nrows=0).columns.tolist()
    if len(parsed_headers) != len(keep):
        raise ValueError('Master-reader header width differs from the cleaned CSV.')
    with storage_lock():
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        manifest = json.loads(MANIFEST_PATH.read_text(encoding='utf-8')) if MANIFEST_PATH.exists() else {}
        name = stem + '.csv'
        path = SAVE_DIR / name
        if path.exists():
            raise FileExistsError(f'{name} already exists in data/cleaned_csvs/. Existing file retained; upload skipped.')
        # If only a stale manifest entry exists, replace it after saving the file.
        manifest[name] = {
            'original_filename': Path(filename).name,
            'cleaned_filename': name,
            'source_hash': hashlib.sha256(raw).hexdigest(),
            'year': year,
            'metadata_rows': metadata_rows,
            'completed_rows': completed,
            'removed_columns': [h for i, h in enumerate(records[0]) if i not in keep],
            'retained_columns': [
                {'original_index': i + 1, 'original_question_id': records[0][i],
                 'cleaned_column': parsed_headers[j]}
                for j, i in enumerate(keep)
            ],
            'rows': len(cleaned) - 1,
            'columns': len(keep),
            'encoding': encoding,
            'delimiter': delimiter,
        }
        tmp = MANIFEST_PATH.with_suffix('.tmp')
        created = False
        try:
            with path.open('xb') as f:
                created = True
                f.write(payload)
            tmp.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
            tmp.replace(MANIFEST_PATH)
        except Exception:
            if created:
                path.unlink(missing_ok=True)
            tmp.unlink(missing_ok=True)
            raise
    return name


def preview(records, key):
    width = len(records[0])
    # Unique, numbered labels are for display only; saved headers stay original.
    labels = [f'{i + 1}: {h}' for i, h in enumerate(records[0])]
    df = pd.DataFrame([r if r else [''] * width for r in records[1:201]], columns=labels)
    st.dataframe(df, hide_index=True, use_container_width=True,
                 column_config={h: st.column_config.TextColumn(width='medium') for h in labels})
    st.caption(f'Showing up to 200 records; the CSV contains all {len(records)-1:,} records after the header.')


# --- Streamlit interface ----------------------------------------------------

def main():
    st.title('Clean CSVs')
    st.write('Remove columns only. All remaining headers, metadata, and response records are retained.')
    with st.expander('Import settings'):
        encoding_choice = st.selectbox('Encoding', ['UTF-8 (with or without BOM)', 'latin-1', 'cp1252'])
        delimiter = st.selectbox('Delimiter', [',', ';', '\t', '|'], format_func=lambda x: 'Tab' if x == '\t' else x)
    uploads = st.file_uploader('Upload CSV files', type=['csv'], accept_multiple_files=True)
    if not uploads:
        st.stop()

    prepared = []
    for index, upload in enumerate(uploads):
        raw = upload.getvalue()
        encoding = ('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf-8') if encoding_choice.startswith('UTF-8') else encoding_choice
        # Preserve the predominant source record newline style where possible.
        line_ending = '\r\n' if b'\r\n' in raw else ('\n' if b'\n' in raw else ('\r' if b'\r' in raw else '\n'))
        key = f'{index}_{hashlib.sha256(raw + upload.name.encode()).hexdigest()}_{encoding}_{delimiter}'
        try:
            records = read_records(raw, encoding, delimiter)
        except (ValueError, UnicodeError, csv.Error) as exc:
            st.error(f'{upload.name}: {exc}')
            continue
        headers = records[0]
        with st.expander(upload.name, expanded=True):
            st.caption(f'{len(records)-1:,} records · {len(headers)} columns')
            recommended = recommend_positions(upload.name, len(headers))
            count = 37 if 'GOVT' in upload.name.upper() else 17
            if recommended:
                st.info(f'Recommended: remove the first {count} columns. Apply only if appropriate.')
            else:
                st.warning(f'This file has {len(headers)} columns. Removing the first {count} would remove every column, so no automatic recommendation is applied.')
            selection_key = f'positions_{key}'
            if selection_key not in st.session_state:
                st.session_state[selection_key] = []
            a, b = st.columns(2)
            a.button('Apply recommendations', key=f'apply_{key}', disabled=not recommended,
                     on_click=lambda k=selection_key, r=recommended: st.session_state.update({k: r.copy()}))
            b.button('Clear selection', key=f'clear_{key}',
                     on_click=lambda k=selection_key: st.session_state.update({k: []}))
            removed = st.multiselect('Columns to REMOVE', list(range(len(headers))),
                                     format_func=lambda i, h=headers: f'{i+1}: {h[i]}', key=selection_key)
            try:
                cleaned, keep = remove_columns(records, removed)
                payload = encode_records(cleaned, encoding, delimiter, line_ending)
                # Verify the actual exported CSV round-trips without changing fields.
                if read_records(payload, encoding, delimiter) != cleaned:
                    raise ValueError('Export verification failed.')
            except (ValueError, UnicodeError, csv.Error) as exc:
                st.error(str(exc))
                continue
            a, b, c = st.columns(3)
            a.metric('Original columns', len(headers))
            b.metric('Remaining columns', len(keep))
            c.metric('Records retained', f'{len(cleaned)-1:,} / {len(records)-1:,}')
            st.write('Retained headers:', [headers[i] for i in keep])
            left, right = st.tabs(['Cleaned data', 'Original data'])
            with left:
                preview(cleaned, key)
            with right:
                preview(records, key)
            try:
                stem, _ = naming_info(upload.name, records)
                download_name = stem + '.csv'
                can_save = True
                st.caption(f'Project filename: {download_name}')
                if (SAVE_DIR / download_name).exists():
                    st.warning(f'{download_name} already exists in data/cleaned_csvs/. It will not be overwritten or saved with a suffix.')
            except ValueError as exc:
                download_name = 'cleaned_' + Path(upload.name).name
                st.warning(f'Project saving unavailable: {exc} You can still download the CSV.')
                can_save = False
            st.download_button('Download cleaned CSV', payload, file_name=download_name, mime='text/csv', key=f'download_{key}')
            prepared.append((upload.name, raw, records, cleaned, keep, payload, encoding, delimiter, download_name, can_save))

    if prepared:
        st.divider()
        st.header('Export and save')
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
            for i, item in enumerate(prepared, 1):
                archive.writestr(f'{i:03d}_{item[8]}', item[5])
        st.download_button('Download all cleaned CSVs (ZIP)', buffer.getvalue(), file_name='cleaned_csvs.zip', mime='application/zip')
        eligible = [item for item in prepared if item[9]]
        existing = [item for item in eligible if (SAVE_DIR / item[8]).exists()]
        new = [item for item in eligible if not (SAVE_DIR / item[8]).exists()]
        if existing:
            st.warning('Already saved (will be skipped): ' + ', '.join(sorted({item[8] for item in existing})))
        collisions = [name for name, count in Counter(item[8] for item in new).items() if count > 1]
        if collisions:
            st.warning('Multiple uploads target the same filename: ' + ', '.join(collisions) + '. Only the first successfully saved file will be retained.')
        if st.button('Save all cleaned CSVs', type='primary', disabled=not new or not all(item[9] for item in prepared) or len(prepared) != len(uploads)):
            for item in eligible:
                try:
                    saved = save_dataset(*item[:8])
                    st.success(f'Saved {item[0]} as {saved}')
                except FileExistsError:
                    st.warning(f'{item[8]} already exists. Skipped {item[0]}; existing file retained.')
                except (OSError, ValueError, UnicodeError) as exc:
                    st.error(f'{item[0]}: {exc}')
        st.caption('Each survey filename is saved only once. Existing CSVs and their manifest entries are not overwritten. Downloads remain available.')



main()
