#!/usr/bin/env python3
"""
Compare files with 'ENa11y' in the English folder to files with 'SPa11y' in the Spanish folder.
This re-uses extraction/heuristic functions from compare_translations.py using runpy.run_path
so we avoid duplicating PDF parsing logic.

Produces a small report at the downloads folder: spa_en_specials_report.txt
"""
import os
import re
import runpy
from pathlib import Path

# Paths (update if necessary)
EN_DIR = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN"
SP_DIR = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\SP"
REPORT_PATH = r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\spa_en_specials_report.txt"

# load functions from compare_translations.py without executing its CLI main()
script_path = r"C:\Users\DanielW1814\Desktop\Python Scripts\compare_translations.py"
ns = runpy.run_path(script_path, run_name="__loaded__")
extract_pdf_info = ns.get('extract_pdf_info')
analyze_pair = ns.get('analyze_pair')

if not extract_pdf_info or not analyze_pair:
    raise RuntimeError("Required functions not found in compare_translations.py")

EN_RE = re.compile(r"_ENa11y\.pdf$", re.IGNORECASE)
SP_RE = re.compile(r"_SPa11y\.pdf$", re.IGNORECASE)

# find files
en_files = []
sp_files = []
for root, _, files in os.walk(EN_DIR):
    for f in files:
        if EN_RE.search(f):
            en_files.append(os.path.join(root, f))
for root, _, files in os.walk(SP_DIR):
    for f in files:
        if SP_RE.search(f):
            sp_files.append(os.path.join(root, f))

# build key: filename with the trailing _ENa11y/_SPa11y removed (case-insensitive)
def key_from_path(p, kind='en'):
    b = os.path.basename(p)
    if kind == 'en':
        return EN_RE.sub('', b)
    else:
        return SP_RE.sub('', b)

en_map = {key_from_path(p, 'en'): p for p in en_files}
sp_map = {key_from_path(p, 'sp'): p for p in sp_files}

common = sorted(set(en_map.keys()) & set(sp_map.keys()))

with open(REPORT_PATH, 'w', encoding='utf-8') as rpt:
    rpt.write('SPa11y/ENa11y comparison report\n')
    rpt.write('Found {} ENa11y files and {} SPa11y files. Matched pairs: {}\n\n'.format(len(en_files), len(sp_files), len(common)))

    if not common:
        rpt.write('No matching base names found between ENa11y and SPa11y files.\n')
    for key in common:
        en_p = en_map[key]
        sp_p = sp_map[key]
        print(f"Comparing:\n EN: {en_p}\n SP: {sp_p}\n")
        rpt.write(f"=== Pair: {key} ===\n")
        rpt.write(f"EN: {en_p}\nSP: {sp_p}\n\n")
        try:
            en_info = extract_pdf_info(en_p)
            sp_info = extract_pdf_info(sp_p)
            metrics = analyze_pair(en_info, sp_info)
        except Exception as e:
            rpt.write(f"Error extracting/analyzing pair: {e}\n\n")
            continue

        # write a compact summary
        summary_lines = [
            f"page_count_en: {metrics.get('page_count_en')}",
            f"page_count_sp: {metrics.get('page_count_sp')}",
            f"total_words_en: {metrics.get('total_words_en')}",
            f"total_words_sp: {metrics.get('total_words_sp')}",
            f"word_count_ratio: {metrics.get('word_count_ratio')}",
            f"image_count_en: {metrics.get('image_count_en')}",
            f"image_count_sp: {metrics.get('image_count_sp')}",
            f"number_overlap: {metrics.get('number_overlap')}",
            f"figure_number_overlap: {metrics.get('figure_number_overlap')}",
            f"likely_translation: {metrics.get('likely_translation')}",
        ]
        rpt.write('\n'.join(summary_lines) + '\n\n')

    # list unmatched (if any)
    unmatched_en = sorted([p for k, p in en_map.items() if k not in sp_map])
    unmatched_sp = sorted([p for k, p in sp_map.items() if k not in en_map])
    rpt.write('--- Unmatched ENa11y files (no SPa11y counterpart) ---\n')
    for p in unmatched_en:
        rpt.write(p + '\n')
    rpt.write('\n--- Unmatched SPa11y files (no ENa11y counterpart) ---\n')
    for p in unmatched_sp:
        rpt.write(p + '\n')

print(f"Wrote report to: {REPORT_PATH}")
