#!/usr/bin/env python3
"""Create a per-file mapping of duplicates from duplicates_report.csv

Outputs:
 - duplicates_map.csv : columns (path, group_id, canonical_path, is_canonical, group_type, group_key, language, size, sha256)
 - duplicates_map.txt : human readable mapping: canonical -> duplicate list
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


def build_map(rows):
    groups = defaultdict(list)
    for r in rows:
        gid = r.get('group_id') or r.get('group') or 'UNKNOWN'
        groups[gid].append(r)

    mapping = []
    human = {}
    for gid, items in groups.items():
        # pick canonical: prefer an EN file if present, else first item
        canonical = None
        for it in items:
            if (it.get('language') or '').upper() == 'EN':
                canonical = it
                break
        if canonical is None:
            canonical = items[0]

        canonical_path = canonical.get('path')
        human[canonical_path] = []
        for it in items:
            is_canon = (it.get('path') == canonical_path)
            mapping.append({
                'path': it.get('path'),
                'group_id': gid,
                'canonical_path': canonical_path,
                'is_canonical': 'yes' if is_canon else 'no',
                'group_type': it.get('group_type',''),
                'group_key': it.get('group_key',''),
                'language': it.get('language',''),
                'size': it.get('size',''),
                'sha256': it.get('sha256',''),
            })
            if not is_canon:
                human[canonical_path].append(it.get('path'))

    return mapping, human


def write_outputs(mapping, human, out_csv, out_txt):
    if mapping:
        fieldnames = list(mapping[0].keys())
        with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for row in mapping:
                writer.writerow(row)
        print(f"Wrote map CSV to: {out_csv}")

    with open(out_txt, 'w', encoding='utf-8') as fh:
        for canon, dups in human.items():
            fh.write(f"Canonical: {canon}\n")
            if dups:
                for d in dups:
                    fh.write(f"  - {d}\n")
            else:
                fh.write("  (no duplicates)\n")
            fh.write("\n")
    print(f"Wrote human-readable map to: {out_txt}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--in-csv', required=True)
    parser.add_argument('--out-csv', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\duplicates_map.csv")
    parser.add_argument('--out-txt', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\duplicates_map.txt")
    args = parser.parse_args()

    rows = load_rows(args.in_csv)
    mapping, human = build_map(rows)
    write_outputs(mapping, human, args.out_csv, args.out_txt)


if __name__ == '__main__':
    main()
