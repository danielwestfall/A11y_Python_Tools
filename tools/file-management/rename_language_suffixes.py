#!/usr/bin/env python3
"""
Small utility to rename files that end with _1 or _2 (before the extension)
into a language suffix (_SP or _EN).
Usage:
    python rename_language_suffixes.py --folder "C:\path\to\folder" --suffix _SP

This script walks the folder recursively and renames the first occurrence of
`_1` or `_2` immediately before the extension to the provided suffix.
"""
import argparse
import os
import re
import sys

def rename_folder(folder, target_suffix, dry=False):
    pattern = re.compile(r'_[12](?=\.)')
    renamed = []
    for root, dirs, files in os.walk(folder):
        for fname in files:
            if pattern.search(fname):
                newname = pattern.sub(target_suffix, fname, count=1)
                src = os.path.join(root, fname)
                dst = os.path.join(root, newname)
                if dry:
                    print(f"Would rename: {src} -> {dst}")
                    renamed.append((src, dst))
                    continue
                try:
                    os.rename(src, dst)
                    print(f"Renamed: {src} -> {dst}")
                    renamed.append((src, dst))
                except Exception as e:
                    print(f"Failed: {src} -> {dst}: {e}", file=sys.stderr)
    return renamed

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Rename trailing _1/_2 before extension to a language suffix (_SP/_EN)")
    parser.add_argument('--folder', required=True, help='Folder to walk (recursive)')
    parser.add_argument('--suffix', required=True, help="Target suffix to replace with (e.g. _SP or _EN)")
    parser.add_argument('--dry-run', action='store_true', help='Show what would be renamed without changing files')
    args = parser.parse_args()

    folder = args.folder
    if not os.path.isdir(folder):
        print(f"Folder not found: {folder}", file=sys.stderr)
        sys.exit(2)

    results = rename_folder(folder, args.suffix, dry=args.dry_run)
    print(f"Total renamed: {len(results)}")
