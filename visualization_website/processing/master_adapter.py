"""Prepare temporary inputs for the original, unchanged preprocessing pipeline."""
import csv
import json
import tempfile
from pathlib import Path

import pandas as pd
from .preprocessing import load_codebook, preprocess


def load_manifest(path):
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def build_master_from_cleaned(codebook_path, cleaned_dir, manifest_path,
                              require_all=False, positions='original'):
    """Use only available mapped surveys; never modify permanent input files."""
    if positions not in ('original', 'cleaned'):
        raise ValueError('Invalid codebook column position mode.')
    cb = load_codebook(codebook_path)
    cb = cb[~cb.survey.astype(str).str.contains('alternate', case=False)]
    manifest = load_manifest(manifest_path)
    available = {p.name: p for p in Path(cleaned_dir).glob('omnibus_*.csv')}
    groups, extra, used, hashes = [], [], set(), set()
    with tempfile.TemporaryDirectory(prefix='omnibus_') as directory:
        root = Path(directory)
        for filename, group in cb.groupby('filename', sort=False):
            filename = str(filename)
            if Path(filename).name != filename or '/' in filename or '\\' in filename:
                raise ValueError(f'Invalid codebook filename: {filename}')
            # Exact saved name takes priority; otherwise use original filename.
            matches = ([filename] if filename in available else [
                name for name in available if str(manifest.get(name, {}).get('original_filename', '')).casefold() == filename.casefold()
            ])
            if not matches:
                extra.append([filename, '', 'Dataset not uploaded yet; skipped', 0])
                continue
            if len(matches) != 1:
                raise ValueError(f'Multiple cleaned datasets match {filename}: {matches}. Select an exact filename in the codebook.')
            name = matches[0]
            if name in used:
                raise ValueError(f'{name} is mapped more than once.')
            info = manifest.get(name, {})
            digest = info.get('source_hash')
            if digest and digest in hashes:
                raise ValueError(f'{name} duplicates another mapped upload.')
            if digest:
                hashes.add(digest)
            used.add(name)
            with available[name].open(encoding=info.get('encoding', 'utf-8-sig'), newline='') as handle:
                records = list(csv.reader(handle, delimiter=info.get('delimiter', ','), strict=True))
            if len(records) < 3 or not records[0] or any(len(r) != len(records[0]) for r in records):
                raise ValueError(f'{name}: missing headers or inconsistent record widths.')
            if 'rows' in info and info['rows'] != len(records)-1:
                raise ValueError(f'{name}: record count differs from manifest.')
            if info.get('metadata_rows', 2) != 2 or not any('ImportId' in x for x in records[2]):
                raise ValueError(f'{name}: original Qualtrics metadata rows are required.')
            headers = records[0]
            retained = info.get('retained_columns')
            if retained is not None:
                if len(retained) != len(headers) or any(str(item['original_question_id']) != h for item,h in zip(retained,headers)):
                    raise ValueError(f'{name}: retained headers differ from manifest.')
            group = group.copy()
            for idx, q in group.iterrows():
                if pd.isna(q.column_index):
                    continue
                number = float(q.column_index)
                if not number.is_integer() or number < 1:
                    raise ValueError(f'{name}: invalid column index for {q.variable}.')
                old = int(number)
                qid = str(q.question_id).strip()
                # Match the actual header first; positions are only needed
                # to disambiguate repeated question IDs.
                hits = [i for i, header in enumerate(headers)
                        if header.strip() == qid]
                if not hits:
                    group.loc[idx, 'column_index'] = float('nan')
                    extra.append([filename, q.variable, 'Question removed or unavailable', 0])
                    continue
                if positions == 'original':
                    preferred = [i for i in hits if retained is not None
                                 and retained[i]['original_index'] == old]
                else:
                    preferred = [i for i in hits if i == old - 1]
                removed_duplicate = (positions == 'original' and any(
                    str(h).strip() == qid for h in info.get('removed_columns', [])))
                if len(hits) == 1:
                    pos = hits[0]
                elif len(preferred) == 1:
                    pos = preferred[0]
                else:
                    # Leave unresolved duplicates unmapped rather than guessing.
                    group.loc[idx, 'column_index'] = float('nan')
                    extra.append([filename, q.variable,
                                  f'Ambiguous question {qid}; candidate cleaned columns {[i+1 for i in hits]}; skipped', 0])
                    continue
                if len(hits) == 1 and removed_duplicate and not preferred:
                    extra.append([filename, q.variable,
                                  f'Unique retained question {qid} at column {pos+1}; another occurrence was removed; verify question wording', 0])
                group.loc[idx, 'column_index'] = pos + 1
                if not preferred:
                    extra.append([filename, q.variable,
                                  f'Question ID matched dynamically to column {pos+1}', 0])
            # Restore only the completion flag from recorded metadata, never guess it.
            if 'Finished' not in headers:
                completed = info.get('completed_rows')
                if completed is None:
                    raise ValueError(f'{name}: Finished removed and completion mapping unavailable. Re-save original upload.')
                if any(type(i) is not int or i < 0 or i >= len(records)-3 for i in completed):
                    raise ValueError(f'{name}: invalid completion mapping.')
                completed = set(completed)
                headers.append('Finished')
                records[1].append('Finished')
                records[2].append('{"ImportId":"finished"}')
                for i,row in enumerate(records[3:]):
                    row.append('True' if i in completed else 'False')
            with (root / filename).open('w', encoding='utf-8-sig', newline='') as handle:
                csv.writer(handle).writerows(records)
            groups.append(group)
        # Alternate files are intentionally excluded by the original script.
        full = load_codebook(codebook_path)
        alt = full[full.survey.astype(str).str.contains('alternate', case=False)]
        alt_names = set(alt.filename.astype(str))
        excluded = {name for name in available if name in alt_names or manifest.get(name, {}).get('original_filename') in alt_names}
        for name in sorted(set(available)-used-excluded):
            extra.append([name, '', 'Uploaded dataset has no codebook mapping', 0])
        if require_all and set(available)-used-excluded:
            raise ValueError('Unmapped uploaded datasets: ' + ', '.join(sorted(set(available)-used-excluded)))
        if not groups:
            raise ValueError('No available eligible datasets match the codebook.')
        filtered = pd.concat(groups, ignore_index=True)
        # Keep the same input format as the existing codebook, including Excel cells.
        if Path(codebook_path).suffix.lower() == '.xlsx':
            temp_codebook = root / '_filtered_codebook.xlsx'
            filtered.to_excel(temp_codebook, sheet_name='Master Mapping', index=False)
        else:
            temp_codebook = root / '_filtered_codebook.csv'
            filtered.to_csv(temp_codebook, index=False)
        master, audit = preprocess(temp_codebook, root, allow_proposed=False)
    additional = pd.DataFrame(extra, columns=['filename','variable','issue','count'])
    return master, pd.concat([audit, additional], ignore_index=True)
