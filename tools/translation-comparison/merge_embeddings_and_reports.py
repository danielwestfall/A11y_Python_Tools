#!/usr/bin/env python3
"""
Merge embedding similarities into the main translation CSV and write detailed per-pair reports
for the pairs present in translation_embeddings.csv.

Outputs:
 - C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads/translation_report_with_embeddings.csv
 - C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads/translation_reports_with_embeddings/ (per-pair reports)
"""
import csv
import os
import runpy
from pathlib import Path
import statistics

DOWNLOADS = Path(r"C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads")
MAIN_CSV = DOWNLOADS / 'translation_report_pikepdf.csv'
EMB_CSV = DOWNLOADS / 'translation_embeddings.csv'
OUT_CSV = DOWNLOADS / 'translation_report_with_embeddings.csv'
REPORT_DIR = DOWNLOADS / 'translation_reports_with_embeddings'
REPORT_DIR.mkdir(exist_ok=True)

# load helpers from compare_translations
ns = runpy.run_path(r"C:/Users/DanielW1814/Desktop/Python Scripts/compare_translations.py", run_name='__loaded__')
extract_pdf_info = ns.get('extract_pdf_info')
analyze_pair = ns.get('analyze_pair')

if not MAIN_CSV.exists():
    print('Main CSV not found:', MAIN_CSV)
    raise SystemExit(1)
if not EMB_CSV.exists():
    print('Embeddings CSV not found:', EMB_CSV)
    raise SystemExit(1)

# Read main CSV into list
with MAIN_CSV.open(newline='', encoding='utf-8') as f:
    main_rows = list(csv.DictReader(f))

# Build lookup by normalized en/sp path
def key_of_row(en, sp):
    return (os.path.normcase(os.path.abspath(en or '')), os.path.normcase(os.path.abspath(sp or '')))

main_map = {key_of_row(r.get('en_path'), r.get('sp_path')): r for r in main_rows}

# Read embeddings CSV and merge
emb_rows = []
with EMB_CSV.open(newline='', encoding='utf-8') as f:
    r = csv.DictReader(f)
    for row in r:
        emb_rows.append(row)

# threshold for embedding deciding translation
THRESH = 0.65

merged_count = 0
for er in emb_rows:
    en = er.get('en_path')
    sp = er.get('sp_path')
    key = key_of_row(en, sp)
    sim_raw = er.get('embed_sim')
    try:
        sim = float(sim_raw) if sim_raw not in (None, '', 'None') else None
    except Exception:
        sim = None
    if key in main_map:
        row = main_map[key]
        row['embed_sim'] = sim
        row['embed_reason'] = er.get('reason', '')
        row['likely_translation_embed'] = 'True' if (sim is not None and sim >= THRESH) else 'False'
        # preserve original likely_translation if present
        orig = str(row.get('likely_translation', '')).strip().lower()
        orig_bool = orig in ('true', '1', 'yes')
        emb_bool = sim is not None and sim >= THRESH
        row['likely_translation_combined'] = 'True' if (orig_bool or emb_bool) else 'False'
        merged_count += 1
    else:
        # add as a new row for missing main entries
        newrow = {
            'en_path': en,
            'sp_path': sp,
            'embed_sim': sim,
            'embed_reason': er.get('reason', ''),
            'likely_translation_embed': 'True' if (sim is not None and sim >= THRESH) else 'False',
            'likely_translation_combined': 'True' if (sim is not None and sim >= THRESH) else 'False'
        }
        main_rows.append(newrow)
        main_map[key] = newrow
        merged_count += 1

print(f"Merged embedding scores for {merged_count} pairs into main CSV data (in-memory).")

# Write merged CSV (preserve main headers plus added fields)
# Build headers: existing headers from main_rows[0] plus our columns if not present
base_headers = list(main_rows[0].keys()) if main_rows else ['en_path','sp_path']
extra = ['embed_sim','embed_reason','likely_translation_embed','likely_translation_combined']
headers = base_headers[:]
for h in extra:
    if h not in headers:
        headers.append(h)

with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    for r in main_rows:
        out = {k: r.get(k, '') for k in headers}
        writer.writerow(out)

print('Wrote merged CSV to:', OUT_CSV)

# Now write detailed per-pair reports for all emb_rows (the 33 pairs)
for er in emb_rows:
    en = er.get('en_path')
    sp = er.get('sp_path')
    sim_raw = er.get('embed_sim')
    try:
        sim = float(sim_raw) if sim_raw not in (None, '', 'None') else None
    except Exception:
        sim = None
    # try to create a safe filename from en basename
    base = os.path.splitext(os.path.basename(en))[0]
    safe = base.replace(' ', '_')
    rpt_path = REPORT_DIR / f"{safe}_embed_report.txt"
    try:
        en_info = extract_pdf_info(en)
        sp_info = extract_pdf_info(sp)
        metrics = analyze_pair(en_info, sp_info)
    except Exception as e:
        with rpt_path.open('w', encoding='utf-8') as rf:
            rf.write(f"Error processing pair:\nEN: {en}\nSP: {sp}\nError: {e}\n")
        continue
    with rpt_path.open('w', encoding='utf-8') as rf:
        rf.write(f"EN: {en}\nSP: {sp}\n")
        rf.write(f"embed_sim: {sim}\n\n")
        rf.write('--- Metrics ---\n')
        for k in sorted(metrics.keys()):
            rf.write(f"{k}: {metrics[k]}\n")
        rf.write('\n--- EN sample (first 800 chars) ---\n')
        rf.write((en_info.get('page_texts') and en_info['page_texts'][0][:800]) or '')
        rf.write('\n\n--- SP sample (first 800 chars) ---\n')
        rf.write((sp_info.get('page_texts') and sp_info['page_texts'][0][:800]) or '')

print('Wrote detailed per-pair reports to:', REPORT_DIR)

# Quick summary stats
sims = [float(r['embed_sim']) for r in emb_rows if r.get('embed_sim') not in (None, '', 'None')]
if sims:
    print('Embedding stats: count=', len(sims), 'mean=', statistics.mean(sims), 'median=', statistics.median(sims))
else:
    print('No numeric embed sims found.')
