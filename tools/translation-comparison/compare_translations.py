#!/usr/bin/env python3
"""
compare_translations.py

Find matching English/Spanish PDF pairs (file ending _EN.pdf and _SP.pdf),
extract text and simple structural cues, compute heuristic similarity metrics,
and produce a CSV summary and detailed per-pair report.

This script uses PyMuPDF (fitz) for text & image extraction. Optionally,
if `langdetect` is installed the script will attempt to detect languages.

Usage (PowerShell):
  python .\compare_translations.py --en-folder "C:\path\to\EN" --sp-folder "C:\path\to\SP" --out report.csv

The heuristics are conservative: it checks page counts, per-page word counts,
number token overlap, image counts, and figure label number overlap (e.g.
"Figure 1" vs "Figura 1"). It then emits a simple "likely_translation"
recommendation.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import statistics
from typing import Dict, List, Tuple

try:
    import fitz  # PyMuPDF
except Exception as e:
    raise ImportError("PyMuPDF (fitz) is required. Install with: pip install pymupdf")

try:
    from langdetect import detect
    LANGDETECT_AVAILABLE = True
except Exception:
    LANGDETECT_AVAILABLE = False

NUMBER_RE = re.compile(r"\d+(?:[\.,]\d+)*")
FIGURE_EN_RE = re.compile(r"Figure\s*(\d+)", re.IGNORECASE)
FIGURE_SP_RE = re.compile(r"Figura\s*(\d+)", re.IGNORECASE)


def find_pairs(en_folder: str, sp_folder: str) -> Tuple[List[Tuple[str, str]], List[str], List[str]]:
    """Find pairs where EN file ends with _EN.pdf and SP file ends with _SP.pdf.
    Mirror-directory matching: pairs files by their relative directory plus base name.
    Example: if en_folder contains "docs\report_EN.pdf" and sp_folder contains
    "docs\report_SP.pdf" they will be paired (relative path "docs\report").

    Returns (pairs, unmatched_en_paths, unmatched_sp_paths).
    """
    en_files: Dict[str, str] = {}
    sp_files: Dict[str, str] = {}

    # Walk EN folder and record keys as normalized relative_dir + base (case-normalized)
    for root, _, files in os.walk(en_folder):
        for f in files:
            if f.lower().endswith("_en.pdf"):
                base = re.sub(r"_en\.pdf$", "", f, flags=re.IGNORECASE)
                rel = os.path.relpath(root, en_folder)
                if rel == ".":
                    rel = ""
                key = os.path.normcase(os.path.normpath(os.path.join(rel, base)))
                en_files[key] = os.path.join(root, f)

    # Walk SP folder and record same type of keys
    for root, _, files in os.walk(sp_folder):
        for f in files:
            if f.lower().endswith("_sp.pdf"):
                base = re.sub(r"_sp\.pdf$", "", f, flags=re.IGNORECASE)
                rel = os.path.relpath(root, sp_folder)
                if rel == ".":
                    rel = ""
                key = os.path.normcase(os.path.normpath(os.path.join(rel, base)))
                sp_files[key] = os.path.join(root, f)

    common_keys = sorted(set(en_files) & set(sp_files))
    pairs = [(en_files[k], sp_files[k]) for k in common_keys]
    unmatched_en = [p for k, p in en_files.items() if k not in sp_files]
    unmatched_sp = [p for k, p in sp_files.items() if k not in en_files]
    return pairs, unmatched_en, unmatched_sp


def extract_pdf_info(path: str) -> Dict:
    """Extract text by page, page count, word counts per page, image count, numbers and figure labels."""
    doc = fitz.open(path)
    page_texts = []
    page_word_counts = []
    numbers = set()
    figure_numbers = set()
    total_images = 0

    for p in doc:
        text = p.get_text("text") or ""
        page_texts.append(text)
        words = re.findall(r"\w+'?'?\w+|\w+", text)
        page_word_counts.append(len(words))

        # numbers
        for m in NUMBER_RE.findall(text):
            numbers.add(m.replace(',', '').replace(' ', ''))

        # figure labels
        for m in FIGURE_EN_RE.findall(text):
            figure_numbers.add(m)
        for m in FIGURE_SP_RE.findall(text):
            figure_numbers.add(m)

        # images on page
        try:
            imgs = p.get_images(full=True)
            total_images += len(imgs)
        except Exception:
            # older PyMuPDF versions may behave differently; ignore if it fails
            pass

    metadata = doc.metadata or {}
    doc.close()

    return {
        "path": path,
        "page_count": len(page_texts),
        "page_texts": page_texts,
        "page_word_counts": page_word_counts,
        "total_words": sum(page_word_counts),
        "numbers": numbers,
        "figure_numbers": figure_numbers,
        "image_count": total_images,
        "metadata": metadata,
    }


def extract_pikepdf_info(path: str) -> Dict:
    """Extract simple pikepdf-based info: count of /Alt entries and structure tree presence.
    This is optional and only works if pikepdf is installed.
    """
    try:
        import pikepdf
    except Exception:
        return {"alt_count": None, "has_structtree": None}

    alt_count = 0
    has_struct = False
    try:
        with pikepdf.open(path) as pdf:
            struct_tree = pdf.Root.get("/StructTreeRoot")
            has_struct = struct_tree is not None
            for obj in pdf.objects:
                if isinstance(obj, pikepdf.Dictionary) and "/Alt" in obj:
                    alt_count += 1
    except Exception:
        return {"alt_count": None, "has_structtree": None}

    return {"alt_count": alt_count, "has_structtree": has_struct}


def embed_texts_and_compare(en_info: Dict, sp_info: Dict, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2") -> Dict:
    """Compute cross-lingual embedding similarity using sentence-transformers.
    Returns dict with embedding similarity or empty dict if sentence-transformers not available.
    """
    try:
        from sentence_transformers import SentenceTransformer
        import numpy as np
    except Exception:
        return {"embed_sim": None}

    # Build a representative text for each doc: sample first N pages, short snippets
    def build_sample_text(info: Dict, max_pages: int = 8, chars_per_page: int = 800) -> str:
        texts = []
        for t in info.get("page_texts", [])[:max_pages]:
            s = t.strip().replace('\n', ' ')
            texts.append(s[:chars_per_page])
        return "\n".join(texts)[: (max_pages * chars_per_page)]

    text_en = build_sample_text(en_info)
    text_sp = build_sample_text(sp_info)

    if not text_en or not text_sp:
        return {"embed_sim": None}

    try:
        model = SentenceTransformer(model_name)
        emb_en = model.encode([text_en], convert_to_numpy=True)[0]
        emb_sp = model.encode([text_sp], convert_to_numpy=True)[0]
        # cosine similarity
        dot = float(np.dot(emb_en, emb_sp))
        denom = float(np.linalg.norm(emb_en) * np.linalg.norm(emb_sp))
        sim = dot / denom if denom else 0.0
        return {"embed_sim": float(sim)}
    except Exception:
        return {"embed_sim": None}


def common_fraction(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def analyze_pair(en_info: Dict, sp_info: Dict, page_tolerance: float = 2.0) -> Dict:
    """Compute heuristic metrics and decide if likely translation."""
    metrics = {}
    metrics['en_path'] = en_info['path']
    metrics['sp_path'] = sp_info['path']
    metrics['page_count_en'] = en_info['page_count']
    metrics['page_count_sp'] = sp_info['page_count']
    metrics['page_count_equal'] = en_info['page_count'] == sp_info['page_count']

    # Word counts
    en_words = en_info['total_words']
    sp_words = sp_info['total_words']
    metrics['total_words_en'] = en_words
    metrics['total_words_sp'] = sp_words
    metrics['word_count_ratio'] = (sp_words / en_words) if en_words else 0.0

    # Per-page ratio deviation (if same page count)
    per_page_devs = []
    if en_info['page_count'] and sp_info['page_count'] and en_info['page_count'] == sp_info['page_count']:
        for en_c, sp_c in zip(en_info['page_word_counts'], sp_info['page_word_counts']):
            if en_c == 0 and sp_c == 0:
                per_page_devs.append(1.0)
            elif en_c == 0:
                per_page_devs.append(0.0)
            else:
                per_page_devs.append(min(sp_c / en_c, en_c / sp_c))
        metrics['per_page_median_sim'] = statistics.median(per_page_devs) if per_page_devs else 0.0
    else:
        metrics['per_page_median_sim'] = 0.0

    # Image counts
    metrics['image_count_en'] = en_info['image_count']
    metrics['image_count_sp'] = sp_info['image_count']
    metrics['image_count_equal'] = en_info['image_count'] == sp_info['image_count']

    # Number overlap
    num_frac = common_fraction(en_info['numbers'], sp_info['numbers'])
    metrics['number_overlap'] = num_frac

    # Figure numbers overlap
    fig_frac = common_fraction(en_info['figure_numbers'], sp_info['figure_numbers'])
    metrics['figure_number_overlap'] = fig_frac

    # Simple language detection (optional)
    if LANGDETECT_AVAILABLE:
        try:
            metrics['lang_en_detected'] = detect(" ".join(en_info['page_texts'][:3]))
        except Exception:
            metrics['lang_en_detected'] = ''
        try:
            metrics['lang_sp_detected'] = detect(" ".join(sp_info['page_texts'][:3]))
        except Exception:
            metrics['lang_sp_detected'] = ''
    else:
        metrics['lang_en_detected'] = ''
        metrics['lang_sp_detected'] = ''

    # Heuristic decision rules for 'likely_translation'
    likely = True
    # Must have equal or close page counts (allow small diffs)
    if not metrics['page_count_equal']:
        # allow difference if within page_tolerance pages
        if abs(metrics['page_count_en'] - metrics['page_count_sp']) > page_tolerance:
            likely = False

    # Word count ratio shouldn't be extreme (between 0.4 and 2.5 typically)
    if not (0.4 <= metrics['word_count_ratio'] <= 2.5):
        likely = False

    # At least some overlap of numbers or same images is a strong clue
    if metrics['number_overlap'] < 0.2 and not metrics['image_count_equal'] and metrics['figure_number_overlap'] < 0.2:
        likely = False

    metrics['likely_translation'] = likely
    return metrics


def write_summary_csv(rows: List[Dict], out_csv: str):
    headers = [
        'en_path', 'sp_path', 'page_count_en', 'page_count_sp', 'page_count_equal',
        'total_words_en', 'total_words_sp', 'word_count_ratio', 'per_page_median_sim',
        'image_count_en', 'image_count_sp', 'image_count_equal', 'number_overlap',
        'figure_number_overlap', 'lang_en_detected', 'lang_sp_detected',
        # pikepdf fields
        'alt_count_en', 'alt_count_sp', 'has_struct_en', 'has_struct_sp',
        # embedding
        'embed_sim',
        'likely_translation'
    ]
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for r in rows:
            # ensure only headers present
            out = {k: r.get(k, '') for k in headers}
            writer.writerow(out)


def main():
    p = argparse.ArgumentParser(description="Compare EN/_EN.pdf and SP/_SP.pdf pairs for likely translations")
    p.add_argument("--en-folder", required=True, help="Folder containing English PDFs (ending _EN.pdf)")
    p.add_argument("--sp-folder", required=True, help="Folder containing Spanish PDFs (ending _SP.pdf)")
    p.add_argument("--out", default="translation_report.csv", help="CSV summary output path")
    p.add_argument("--detailed-dir", default="translation_reports", help="Directory for per-pair detailed text reports")
    p.add_argument("--unmatched-out", default="", help="Path to write unmatched files report (text). If empty, unmatched files are printed to console only.")
    p.add_argument("--mode", choices=["heuristic", "pikepdf", "embed"], default="heuristic", help="Comparison mode: 'heuristic' (default), 'pikepdf' (use pikepdf structural info), or 'embed' (use sentence-transformers embeddings)")
    p.add_argument("--embed-model", default="paraphrase-multilingual-MiniLM-L12-v2", help="SentenceTransformer model name to use for embedding comparisons (embed mode)")
    args = p.parse_args()
    pairs, unmatched_en, unmatched_sp = find_pairs(args.en_folder, args.sp_folder)
    if not pairs:
        print("No matching EN/_EN and SP/_SP pairs found.")
        # still may want to report unmatched
        if args.unmatched_out:
            with open(args.unmatched_out, 'w', encoding='utf-8') as f:
                f.write("Unmatched EN files:\n")
                for pth in unmatched_en:
                    f.write(pth + "\n")
                f.write("\nUnmatched SP files:\n")
                for pth in unmatched_sp:
                    f.write(pth + "\n")
            print(f"Wrote unmatched list to: {args.unmatched_out}")
        return

    if not os.path.exists(args.detailed_dir):
        os.makedirs(args.detailed_dir, exist_ok=True)

    results = []
    for en_path, sp_path in pairs:
        print(f"Analyzing pair:\n  EN: {en_path}\n  SP: {sp_path}")
        en_info = extract_pdf_info(en_path)
        sp_info = extract_pdf_info(sp_path)
        metrics = analyze_pair(en_info, sp_info)

        # optionally enrich with pikepdf structural info
        if args.mode in ("pikepdf",):
            pike_en = extract_pikepdf_info(en_path)
            pike_sp = extract_pikepdf_info(sp_path)
            metrics['alt_count_en'] = pike_en.get('alt_count')
            metrics['alt_count_sp'] = pike_sp.get('alt_count')
            metrics['has_struct_en'] = pike_en.get('has_structtree')
            metrics['has_struct_sp'] = pike_sp.get('has_structtree')
            # boost decision if both have struct tree and similar alt counts
            if (metrics['has_struct_en'] and metrics['has_struct_sp'] and
                    metrics['alt_count_en'] is not None and metrics['alt_count_sp'] is not None):
                if abs((metrics['alt_count_en'] or 0) - (metrics['alt_count_sp'] or 0)) <= 2:
                    # small difference — increase confidence
                    metrics['likely_translation'] = metrics.get('likely_translation', False) or True

        # optionally use embedding check
        if args.mode == 'embed':
            embed_res = embed_texts_and_compare(en_info, sp_info, model_name=args.embed_model)
            metrics.update(embed_res)
            # if embedding similarity is high, override
            sim = metrics.get('embed_sim')
            if sim is not None:
                # threshold can be tuned; 0.65 is a reasonable starting point
                metrics['likely_translation'] = bool(sim >= 0.65)

        results.append(metrics)

        # write detailed report
        base = os.path.splitext(os.path.basename(en_path))[0]
        report_path = os.path.join(args.detailed_dir, f"{base}_report.txt")
        with open(report_path, 'w', encoding='utf-8') as rf:
            rf.write(f"EN: {en_path}\nSP: {sp_path}\n\n")
            for k, v in metrics.items():
                rf.write(f"{k}: {v}\n")
            rf.write("\n--- Sample (first 400 chars) EN page 1 ---\n")
            rf.write((en_info['page_texts'][0][:400] if en_info['page_texts'] else '') + "\n")
            rf.write("\n--- Sample (first 400 chars) SP page 1 ---\n")
            rf.write((sp_info['page_texts'][0][:400] if sp_info['page_texts'] else '') + "\n")

        print(f"  → metrics: likely_translation={metrics.get('likely_translation')} (report: {report_path})")

    # write summary CSV
    write_summary_csv(results, args.out)
    print(f"Summary CSV written to: {args.out}")

    # write unmatched list if requested
    if args.unmatched_out:
        with open(args.unmatched_out, 'w', encoding='utf-8') as f:
            f.write("Unmatched EN files:\n")
            for pth in unmatched_en:
                f.write(pth + "\n")
            f.write("\nUnmatched SP files:\n")
            for pth in unmatched_sp:
                f.write(pth + "\n")
        print(f"Wrote unmatched list to: {args.unmatched_out}")


if __name__ == '__main__':
    main()
