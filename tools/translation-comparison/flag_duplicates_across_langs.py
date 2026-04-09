#!/usr/bin/env python3
"""
Scan English and Spanish folders and flag duplicates.

Produces:
 - CSV report with duplicate groups (`duplicates_report.csv` by default)
 - A small `details/` folder with a text file for each duplicate group

Detection heuristics:
 - exact_hash: files with identical SHA256 hash
 - basename_match: files whose normalized basename (strip language suffixes like _EN/_SP/_1/_2/_ENa11y/_SPa11y) are identical

By default this will scan the Spa11y Ready downloads EN and SP folders under the user's Desktop.
"""

import os
import sys
import argparse
import hashlib
import csv
import re
from collections import defaultdict
from datetime import datetime


def sha256_of_file(path, block_size=65536):
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as f:
            for block in iter(lambda: f.read(block_size), b''):
                h.update(block)
        return h.hexdigest()
    except Exception as e:
        print(f"[WARN] Could not hash {path}: {e}")
        return None


def normalize_basename(filename):
    # Remove extension
    name, _ = os.path.splitext(filename)
    # Common suffixes to strip (case-insensitive)
    # Examples: _EN, _SP, -EN, -SP, _ENa11y, _SPa11y, _1, _2
    norm = name
    # Replace separators with single underscore
    norm = re.sub(r'[\s\-]+', '_', norm)
    # Remove trailing language tokens
    norm = re.sub(r'(_|\b)(ENa11y|SPa11y|ENa11Y|SPa11Y)(_|$)', '_', norm, flags=re.IGNORECASE)
    norm = re.sub(r'(_|\b)(EN|SP)(_|$)', '_', norm, flags=re.IGNORECASE)
    norm = re.sub(r'(_|\b)(1|2)(_|$)', '_', norm, flags=re.IGNORECASE)
    # Collapse multiple underscores
    norm = re.sub(r'_+', '_', norm)
    # Trim underscores
    norm = norm.strip('_').lower()
    return norm


def scan_paths(paths):
    entries = []
    for p in paths:
        if not os.path.isdir(p):
            print(f"[WARN] Path not found or not a directory: {p}")
            continue
        for dirpath, _, filenames in os.walk(p):
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                try:
                    stat = os.stat(full)
                except Exception as e:
                    print(f"[WARN] Could not stat {full}: {e}")
                    continue
                entries.append({
                    'path': full,
                    'filename': fn,
                    'size': stat.st_size,
                    'mtime': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'language': 'EN' if os.path.normcase('\\EN') in os.path.normcase(full) and '\\EN' in full else ('SP' if os.path.normcase('\\SP') in os.path.normcase(full) and '\\SP' in full else ''),
                })
    return entries


def group_duplicates(entries, compute_hash=True):
    hash_map = defaultdict(list)
    basename_map = defaultdict(list)

    for e in entries:
        if compute_hash:
            h = sha256_of_file(e['path'])
        else:
            h = None
        e['sha256'] = h
        e['basename_norm'] = normalize_basename(e['filename'])
        if h:
            hash_map[h].append(e)
        basename_map[e['basename_norm']].append(e)

    # Build groups: exact hash groups with size>1, plus basename groups with >1 but not already identical-hash groups
    groups = []
    seen_paths = set()

    # Exact hash groups
    for h, items in hash_map.items():
        if len(items) > 1:
            group = {
                'type': 'exact_hash',
                'key': h,
                'items': items,
            }
            groups.append(group)
            for it in items:
                seen_paths.add(it['path'])

    # Basename groups (only include items not already grouped by exact hash)
    for bn, items in basename_map.items():
        # filter items not already in seen_paths
        remaining = [it for it in items if it['path'] not in seen_paths]
        if len(remaining) > 1:
            group = {
                'type': 'basename_match',
                'key': bn,
                'items': remaining,
            }
            groups.append(group)
            for it in remaining:
                seen_paths.add(it['path'])

    return groups


def write_reports(groups, out_csv, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    # CSV header
    with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(['group_id', 'group_type', 'group_key', 'path', 'filename', 'language', 'size', 'mtime', 'sha256', 'basename_norm'])
        for i, g in enumerate(groups, start=1):
            gid = f"G{i:04d}"
            # also write a small detail text file for the group
            detail_path = os.path.join(out_dir, f"{gid}_{g['type']}.txt")
            with open(detail_path, 'w', encoding='utf-8') as df:
                df.write(f"Group ID: {gid}\nType: {g['type']}\nKey: {g['key']}\n\n")
                for it in g['items']:
                    writer.writerow([gid, g['type'], g['key'], it['path'], it['filename'], it.get('language',''), it.get('size',''), it.get('mtime',''), it.get('sha256',''), it.get('basename_norm','')])
                    df.write(f"Path: {it['path']}\nFilename: {it['filename']}\nLanguage: {it.get('language','')}\nSize: {it.get('size','')}\nMTime: {it.get('mtime','')}\nSHA256: {it.get('sha256','')}\nBasenameNorm: {it.get('basename_norm','')}\n\n")

    print(f"Wrote CSV report to: {out_csv}")
    print(f"Wrote group details into: {out_dir}")


def print_summary(groups, limit=20):
    print('\nDuplicate groups found: {}'.format(len(groups)))
    for i, g in enumerate(groups[:limit], start=1):
        print(f"\nGroup {i}: type={g['type']} key={g['key']} count={len(g['items'])}")
        for it in g['items']:
            print(f"  - {it['path']} (size={it['size']})")
    if len(groups) > limit:
        print(f"\n... ({len(groups)-limit} more groups omitted from this summary) ...")


def main():
    parser = argparse.ArgumentParser(description='Flag duplicates across EN and SP folders')
    parser.add_argument('--en-folder', help='Path to EN folder', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\EN")
    parser.add_argument('--sp-folder', help='Path to SP folder', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\SP")
    parser.add_argument('--out-csv', help='CSV output path', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\duplicates_report.csv")
    parser.add_argument('--out-dir', help='Folder for group detail files', default=r"C:\Users\DanielW1814\Desktop\Spa11y Ready\downloads\duplicates_details")
    parser.add_argument('--no-hash', help='Skip hashing (faster; only basename groups)', action='store_true')
    args = parser.parse_args()

    paths = [args.en_folder, args.sp_folder]
    print("Scanning these paths:\n  " + "\n  ".join(paths))
    entries = scan_paths(paths)
    print(f"Found {len(entries)} files to analyze.")

    groups = group_duplicates(entries, compute_hash=not args.no_hash)
    if not groups:
        print("No duplicates found.")
        return

    write_reports(groups, args.out_csv, args.out_dir)
    print_summary(groups)


if __name__ == '__main__':
    main()
