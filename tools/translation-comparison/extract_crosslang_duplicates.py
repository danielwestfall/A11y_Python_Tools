#!/usr/bin/env python3
"""Filter duplicates_report.csv for cross-language groups (contain at least one EN and one SP).

Usage:
  python extract_crosslang_duplicates.py --in-csv <duplicates_report.csv> --out-csv <duplicates_crosslang.csv> --out-dir <details_dir>

Writes a CSV with the same columns but only rows that belong to groups containing both languages,
and writes per-group detail text files in the details dir.
"""

import csv
import argparse
import os
from collections import defaultdict


def load_rows(in_csv):
    rows = []
    with open(in_csv, newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            rows.append(r)
    return rows


def group_rows(rows):
    groups = defaultdict(list)
    for r in rows:
        gid = r.get('group_id') or r.get('group') or 'UNKNOWN'
        groups[gid].append(r)
    return groups


def is_crosslang(group_rows):
    langs = set()
    for r in group_rows:
        l = (r.get('language') or '').strip().upper()
        if l:
            langs.add(l)
        else:
            # try to infer from path
            path = r.get('path','')
            if '\\EN\\' in path or path.endswith('\\EN'):
                langs.add('EN')
            if '\\SP\\' in path or path.endswith('\\SP'):
                langs.add('SP')
    return 'EN' in langs and 'SP' in langs


def write_filtered(groups, out_csv, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    # pick header from any row
    sample = None
    for g in groups.values():
        sample = g[0]
        break
    if sample is None:
        print('No rows to write.')
        return

    fieldnames = list(sample.keys())
    with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for gid, rows in groups.items():
            writer.writerows(rows)
            # detail file
            detail_path = os.path.join(out_dir, f"{gid}.txt")
            with open(detail_path, 'w', encoding='utf-8') as df:
                df.write(f"Group: {gid}\nCount: {len(rows)}\n\n")
                for r in rows:
                    df.write(f"{r.get('path','')}\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--in-csv', required=True)
    parser.add_argument('--out-csv', required=True)
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()

    rows = load_rows(args.in_csv)
    groups = group_rows(rows)

    cross_groups = {gid: rows for gid, rows in groups.items() if is_crosslang(rows)}
    print(f"Total groups in source: {len(groups)}")
    print(f"Cross-language groups found: {len(cross_groups)}")

    if not cross_groups:
        print('No cross-language duplicate groups found.')
        return

    write_filtered(cross_groups, args.out_csv, args.out_dir)
    print(f"Wrote cross-language CSV to: {args.out_csv}")
    print(f"Wrote per-group details to: {args.out_dir}")


if __name__ == '__main__':
    main()
