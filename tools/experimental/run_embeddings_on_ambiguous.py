#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Find ambiguous pairs from the existing translation CSV and from the ENa11y/SPa11y special pairs,
compute cross-lingual embedding similarity using sentence-transformers, and write results.

Outputs:
 - C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads/translation_embeddings.csv

Heuristic for "ambiguous": rows in the summary CSV where 'likely_translation' != 'True'.
"""
import csv
import os
import runpy
from pathlib import Path

# Paths
DOWNLOADS = Path(r"C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads")
SUMMARY_CSV = DOWNLOADS / 'translation_report_pikepdf.csv'
OUT_CSV = DOWNLOADS / 'translation_embeddings.csv'

# load functions from compare_translations
script_path = "C:/Users/DanielW1814/Desktop/Python Scripts/compare_translations.py"
ns = runpy.run_path(script_path, run_name='__loaded__')
extract_pdf_info = ns.get('extract_pdf_info')
embed_texts_and_compare = ns.get('embed_texts_and_compare')

if not extract_pdf_info or not embed_texts_and_compare:
    raise RuntimeError('Required functions not found in compare_translations.py')

pairs_to_check = []  # list of (en_path, sp_path, reason)

# 1) Read summary CSV and pick ambiguous rows
if SUMMARY_CSV.exists():
    with open(SUMMARY_CSV, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            likely = str(row.get('likely_translation', '')).strip().lower()
            if likely not in ('true', '1', 'yes'):
                en = row.get('en_path')
                sp = row.get('sp_path')
                if en and sp and os.path.exists(en) and os.path.exists(sp):
                    pairs_to_check.append((en, sp, 'summary_ambiguous'))

# 2) Also include the ENa11y/SPa11y matched pairs (reuse pairing logic from earlier script)
EN_DIR = DOWNLOADS / 'EN'
SP_DIR = DOWNLOADS / 'SP'

import re
EN_RE = re.compile(r'_ENa11y\.pdf$', re.IGNORECASE)
SP_RE = re.compile(r'_SPa11y\.pdf$', re.IGNORECASE)

en_map = {}
sp_map = {}
for root, _, files in os.walk(EN_DIR):
    for f in files:
        if EN_RE.search(f):
            key = EN_RE.sub('', f)
            en_map[key] = os.path.join(root, f)
for root, _, files in os.walk(SP_DIR):
    for f in files:
        if SP_RE.search(f):
            key = SP_RE.sub('', f)
            sp_map[key] = os.path.join(root, f)

for k in sorted(set(en_map.keys()) & set(sp_map.keys())):
    en = en_map[k]
    sp = sp_map[k]
    pairs_to_check.append((en, sp, 'ena11y_spa11y'))

# Deduplicate by full paths
seen = set()
unique_pairs = []
for en, sp, reason in pairs_to_check:
    key = (os.path.normcase(os.path.abspath(en)), os.path.normcase(os.path.abspath(sp)))
    if key in seen:
        continue
    seen.add(key)
    unique_pairs.append((en, sp, reason))

print(f"Pairs to compute embeddings for: {len(unique_pairs)}")

# compute embeddings for each pair
results = []
for en, sp, reason in unique_pairs:
    print(f"Computing embedding sim for:\n EN: {en}\n SP: {sp}\n  reason: {reason}")
    try:
        en_info = extract_pdf_info(en)
        sp_info = extract_pdf_info(sp)
        res = embed_texts_and_compare(en_info, sp_info)
        sim = res.get('embed_sim') if res else None
    except Exception as e:
        sim = None
        print(f"  Error computing embedding: {e}")
    results.append({'en_path': en, 'sp_path': sp, 'embed_sim': sim, 'reason': reason})

# write out CSV
with open(OUT_CSV, 'w', newline='', encoding='utf-8') as f:
    fieldnames = ['en_path', 'sp_path', 'embed_sim', 'reason']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for r in results:
        writer.writerow(r)

print(f"Wrote embeddings CSV to: {OUT_CSV}")
