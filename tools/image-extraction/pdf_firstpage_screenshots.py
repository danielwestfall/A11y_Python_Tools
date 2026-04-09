#!/usr/bin/env python3
"""
Create screenshots (images) of the first page of each PDF in a folder tree.

Uses PyMuPDF (fitz). Default behavior is to scan a folder recursively and write
one PNG per PDF into an output folder preserving a relative path.

Features:
 - --dry-run: only report files found
 - --force: overwrite existing images
 - --workers: parallelism (uses threads)
 - --zoom: scale factor for rendering (1.0 = 72 DPI base)

Example:
    python pdf_firstpage_screenshots.py --input-folder "<input-folder>" --out-folder "<out-folder>" --dry-run

Note: Avoid raw Windows paths with single backslashes inside this file's
top-level docstring to prevent unicode-escape parsing issues.
"""

import os
import sys
import argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed


def find_pdfs(folder):
    for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith('.pdf'):
                yield os.path.join(root, f)


def render_first_page(pdf_path, out_path, zoom=2.0, fmt='png'):
    # Import here to fail fast if missing only when used
    try:
        import fitz  # PyMuPDF
    except Exception as e:
        return (pdf_path, False, f"missing dependency: {e}")

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        return (pdf_path, False, f"open-error: {e}")

    if doc.page_count < 1:
        doc.close()
        return (pdf_path, False, "no-pages")

    try:
        page = doc.load_page(0)
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        out_dir = os.path.dirname(out_path)
        os.makedirs(out_dir, exist_ok=True)
        pix.save(out_path)
        doc.close()
        return (pdf_path, True, out_path)
    except Exception as e:
        try:
            doc.close()
        except Exception:
            pass
        return (pdf_path, False, f"render-error: {e}")


def make_output_path(pdf_path, input_root, output_root, fmt='png'):
    rel = os.path.relpath(pdf_path, input_root)
    rel_noext = os.path.splitext(rel)[0]
    safe = rel_noext.replace(os.path.sep, os.path.sep)
    out_file = safe + '.' + fmt
    out_path = os.path.join(output_root, out_file)
    return out_path


def main():
    p = argparse.ArgumentParser(description='Render first page thumbnails for PDFs')
    p.add_argument('--input-folder', '-i', required=True)
    p.add_argument('--out-folder', '-o', required=True)
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--force', action='store_true')
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--zoom', type=float, default=2.0, help='Scale factor for rendering (default 2.0)')
    p.add_argument('--format', choices=['png','jpg','jpeg'], default='png')
    args = p.parse_args()

    input_root = os.path.abspath(args.input_folder)
    output_root = os.path.abspath(args.out_folder)

    if not os.path.isdir(input_root):
        print(f"Input folder not found: {input_root}")
        sys.exit(2)

    pdfs = list(find_pdfs(input_root))
    print(f"Found {len(pdfs)} PDF files under: {input_root}")

    if args.dry_run:
        # Print first 20 files as sample
        sample = pdfs[:20]
        for pth in sample:
            out = make_output_path(pth, input_root, output_root, fmt=args.format)
            print(f"Would render: {pth} -> {out}")
        print("Dry-run complete.")
        return

    tasks = []
    for pdf in pdfs:
        out_path = make_output_path(pdf, input_root, output_root, fmt=args.format)
        if os.path.exists(out_path) and not args.force:
            # skip existing
            continue
        tasks.append((pdf, out_path))

    print(f"Rendering {len(tasks)} thumbnails to: {output_root} (workers={args.workers})")

    results = []
    if args.workers and args.workers > 1:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = [ex.submit(render_first_page, pdf, out, args.zoom, args.format) for pdf, out in tasks]
            for fut in as_completed(futures):
                results.append(fut.result())
    else:
        for pdf, out in tasks:
            results.append(render_first_page(pdf, out, args.zoom, args.format))

    ok = [r for r in results if r[1] is True]
    bad = [r for r in results if r[1] is not True]
    print(f"Rendered: {len(ok)} succeeded, {len(bad)} failed")
    if bad:
        print("Some failures (showing up to 20):")
        for r in bad[:20]:
            print(f" - {r[0]} : {r[2]}")


if __name__ == '__main__':
    main()
