#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path
from typing import Any, Dict, Tuple, Optional, List, Set
import re

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    DictionaryObject, ArrayObject, IndirectObject,
    NameObject, TextStringObject,
)

# ---- PDF NameObject keys ----
K_STRUCTTREEROOT = NameObject("/StructTreeRoot")
K_LANG = NameObject("/Lang")
K_K = NameObject("/K")
K_S = NameObject("/S")
K_ALT = NameObject("/Alt")
K_ACTUALTEXT = NameObject("/ActualText")
K_T = NameObject("/T")
K_PG = NameObject("/Pg")
K_PAGES = NameObject("/Pages")
K_KIDS = NameObject("/Kids")
K_TYPE = NameObject("/Type")
K_SUBTYPE = NameObject("/Subtype")
K_CONTENTS = NameObject("/Contents")

DEFAULT_SUFFIX = "_set_english_on_triggers"

# --- Regex helpers for content streams ---
# Find BDC blocks with an MCID and capture the body up to EMC
RE_MCID_BLOCK = re.compile(
    rb'<<[^>]*?/MCID\s+(?P<id>\d+)[^>]*?>>\s*BDC(?P<body>.*?)EMC',
    re.DOTALL
)
# Extract text-bearing tokens
RE_STR_LIT = re.compile(rb'\((?:\\.|[^()])*?\)')       # ( ... )
RE_STR_HEX = re.compile(rb'<[0-9A-Fa-f\s]+>')          # < ... >

def _as_obj(x: Any):
    if isinstance(x, IndirectObject):
        try:
            return x.get_object()
        except Exception:
            return None
    return x

def _as_dict(x: Any) -> Optional[DictionaryObject]:
    o = _as_obj(x)
    return o if isinstance(o, DictionaryObject) else None

def _safe_get(d: DictionaryObject, k: NameObject):
    try:
        return d.get(k)
    except Exception:
        return None

# ---------- Content extraction / normalization ----------

def _gather_page_stream_bytes(page_dict: DictionaryObject) -> bytes:
    contents = _safe_get(page_dict, K_CONTENTS)
    data = b""
    if contents is None:
        return data
    if isinstance(contents, ArrayObject):
        for item in contents:
            s = _as_dict(item)
            if s is not None and hasattr(s, "get_data"):
                try:
                    data += s.get_data() + b"\n"
                except Exception:
                    pass
    else:
        s = _as_dict(contents)
        if s is not None and hasattr(s, "get_data"):
            try:
                data += s.get_data()
            except Exception:
                pass
    return data

def _build_mcid_map_for_page(page_dict: DictionaryObject) -> Dict[int, bytes]:
    mcid_map: Dict[int, bytes] = {}
    blob = _gather_page_stream_bytes(page_dict)
    if not blob:
        return mcid_map
    for m in RE_MCID_BLOCK.finditer(blob):
        try:
            mcid = int(m.group("id"))
        except Exception:
            continue
        body = m.group("body")
        mcid_map[mcid] = mcid_map.get(mcid, b"") + body + b"\n"
    return mcid_map

def _decode_hex_string(token: bytes) -> bytes:
    """
    Decode a hex string token like <004C007900...>. Returns raw bytes.
    Removes angle brackets and spaces; ignores errors.
    """
    try:
        s = token.strip()
        if not (s.startswith(b"<") and s.endswith(b">")):
            return b""
        hex_part = b"".join(s[1:-1].split())
        raw = bytes.fromhex(hex_part.decode("ascii"))
        # Drop NULs so UTF-16BE like 00 4C 00 79 ... becomes ASCII-ish L y ...
        raw = raw.replace(b"\x00", b"")
        return raw
    except Exception:
        return b""

def _decode_literal_string(token: bytes) -> bytes:
    """
    Decode a literal string token like (L\\)yrics). Returns raw bytes (not unicode).
    We unescape common sequences; final matching is case-insensitive on bytes.
    """
    try:
        inner = token[1:-1]  # strip ( )
        inner = inner.replace(b"\\\\", b"\\").replace(b"\\(", b"(").replace(b"\\)", b")")
        return inner
    except Exception:
        return b""

def _extract_text_bytes_from_body(body: bytes) -> List[bytes]:
    """Return a list of raw text bytes from all string tokens in a BDC body."""
    out: List[bytes] = []
    for lit in RE_STR_LIT.findall(body):
        out.append(_decode_literal_string(lit))
    for hx in RE_STR_HEX.findall(body):
        raw = _decode_hex_string(hx)
        if raw:
            out.append(raw)
    return out

def _normalize_for_match(bs: bytes) -> bytes:
    """
    Normalize text for robust substring matching:
    - lowercase
    - remove non-letters (a-z)
    """
    s = bs.lower()
    # keep ASCII letters only; drop everything else (kerning numbers, punctuation, etc.)
    return re.sub(rb'[^a-z]+', b'', s)

# ---------- Page enumeration ----------

def _iter_pages(root_catalog: DictionaryObject):
    pages = _as_dict(_safe_get(root_catalog, NameObject("/Pages")))
    if pages is None:
        return
    stack = [pages]
    while stack:
        node = _as_dict(stack.pop())
        if node is None:
            continue
        kids = _as_obj(_safe_get(node, NameObject("/Kids")))
        if not isinstance(kids, ArrayObject):
            continue
        for kid in kids:
            kd = _as_dict(kid)
            if kd is None:
                continue
            typ = _safe_get(kd, K_TYPE)
            if typ == NameObject("/Page"):
                yield kd
            elif typ == NameObject("/Pages"):
                stack.append(kd)

def _index_pages(root_catalog: DictionaryObject) -> List[DictionaryObject]:
    return [p for p in _iter_pages(root_catalog)]

def _page_dict_eq(a: DictionaryObject, b: DictionaryObject) -> bool:
    try:
        return a.indirect_reference.idnum == b.indirect_reference.idnum  # type: ignore[attr-defined]
    except Exception:
        return a is b

# ---------- Tag scanning & matching ----------

def _node_local_text(obj: DictionaryObject) -> List[str]:
    out: List[str] = []
    for key in (K_ALT, K_ACTUALTEXT, K_T):
        val = _safe_get(obj, key)
        if isinstance(val, (TextStringObject, str)):
            out.append(str(val))
    kids = _safe_get(obj, K_K)
    if isinstance(kids, ArrayObject):
        for item in kids:
            if isinstance(item, (TextStringObject, str)):
                out.append(str(item))
    elif isinstance(kids, (TextStringObject, str)):
        out.append(str(kids))
    return out

def _set_tag_lang(tag: DictionaryObject, lang: str) -> bool:
    new_val = TextStringObject(lang.strip())
    cur = _safe_get(tag, K_LANG)
    if cur is None or str(cur) != str(new_val):
        tag[K_LANG] = new_val
        return True
    return False

def _build_page_mcid_cache(pages: List[DictionaryObject]) -> Dict[int, Dict[int, bytes]]:
    cache: Dict[int, Dict[int, bytes]] = {}
    for idx, page in enumerate(pages):
        cache[idx] = _build_mcid_map_for_page(page)
    return cache

def _process_struct_tree_set_english_on_triggers(
    catalog: DictionaryObject,
    triggers: List[str],
    english_lang: str,
    verbose: bool = True
) -> Dict[str, int]:
    counters = {
        "struct_root_present": 0,
        "tags_seen": 0,
        "tags_set_english": 0,
        "mcid_checks": 0,
        "mcid_hits": 0,
    }
    if not triggers:
        return counters

    # Prepare trigger variants
    trig_raw = [t.strip().lower() for t in triggers if t.strip()]
    trig_bytes = [t.encode("utf-8") for t in trig_raw]
    trig_norm = [t.encode("utf-8") for t in trig_raw]  # same for now

    struct_root = _safe_get(catalog, K_STRUCTTREEROOT)
    if struct_root is None:
        return counters
    sr = _as_dict(struct_root)
    if sr is None:
        return counters
    counters["struct_root_present"] = 1

    # Page index + MCID maps
    pages = _index_pages(catalog)
    def page_index_for_dict(pg: DictionaryObject) -> int:
        for i, p in enumerate(pages):
            if _page_dict_eq(p, pg):
                return i
        return -1
    page_mcid_cache: Dict[int, Dict[int, bytes]] = {}

    def mcid_body_contains(pg_dict: Optional[DictionaryObject], mcid: int) -> bool:
        if pg_dict is None:
            return False
        idx = page_index_for_dict(pg_dict)
        if idx < 0:
            return False
        if idx not in page_mcid_cache:
            page_mcid_cache[idx] = _build_mcid_map_for_page(pages[idx])
        counters["mcid_checks"] += 1
        body = page_mcid_cache[idx].get(mcid)
        if not body:
            return False

        # Gather all token strings in this MCID body
        tokens = _extract_text_bytes_from_body(body)
        if not tokens:
            # quick raw check too (covers producers writing readable bytes)
            raw = body.lower().replace(b"\x00", b"")
            for tb in trig_bytes:
                if tb in raw:
                    counters["mcid_hits"] += 1
                    return True
            return False

        # Check: (1) any token contains trigger; (2) concatenated/normalized contains trigger
        concat = b"".join(tokens)
        concat_norm = _normalize_for_match(concat)
        for t in trig_bytes:
            # token-wise check
            for tok in tokens:
                if t in tok.lower():
                    counters["mcid_hits"] += 1
                    return True
        for t in trig_norm:
            if t in concat_norm:
                counters["mcid_hits"] += 1
                return True
        return False

    def tag_matches(tag: DictionaryObject) -> bool:
        # A) Tag's structure type name (/S) may include the trigger (e.g., /H2_Lyrics)
        sname = _safe_get(tag, K_S)
        if sname is not None:
            s = str(sname).lower().lstrip("/")
            for t in trig_raw:
                if t in s:
                    return True

        # B) Local metadata fields
        locals_joined = " ".join(_node_local_text(tag)).lower()
        for t in trig_raw:
            if t in locals_joined:
                return True

        # C) MCRs under this tag's /K (own content only)
        current_pg = _as_dict(_safe_get(tag, K_PG))  # might be provided at tag level
        kids = _safe_get(tag, K_K)
        if kids is None:
            return False

        def check_mcr_dict(d: DictionaryObject) -> bool:
            mcid = d.get(NameObject("/MCID"))
            if not isinstance(mcid, int):
                # also consider /ActualText on MCR dicts
                at = _safe_get(d, K_ACTUALTEXT)
                if isinstance(at, (TextStringObject, str)):
                    atl = str(at).lower()
                    return any(t in atl for t in trig_raw)
                return False
            pg = _as_dict(_safe_get(d, K_PG)) or current_pg
            return mcid_body_contains(pg, mcid)

        if isinstance(kids, ArrayObject):
            for item in kids:
                if isinstance(item, int):
                    if current_pg is not None and mcid_body_contains(current_pg, int(item)):
                        return True
                elif isinstance(item, (DictionaryObject, IndirectObject)):
                    od = _as_dict(item)
                    if od is None:
                        continue
                    # Child structure element? it will be handled on its own.
                    if K_S in od:
                        continue
                    if check_mcr_dict(od):
                        return True
        elif isinstance(kids, int):
            if current_pg is not None and mcid_body_contains(current_pg, int(kids)):
                return True
        elif isinstance(kids, (DictionaryObject, IndirectObject)):
            od = _as_dict(kids)
            if od is not None and K_S not in od and check_mcr_dict(od):
                return True

        return False

    def walk(node: Any):
        tag = _as_dict(node)
        if tag is None:
            return
        counters["tags_seen"] += 1

        if tag_matches(tag):
            if _set_tag_lang(tag, english_lang):
                counters["tags_set_english"] += 1
                if verbose:
                    tname = _safe_get(tag, K_S)
                    print(f"  - Set /Lang={english_lang} on tag '{tname or 'Unknown'}'")

        # Recurse to structural children only
        kids = _safe_get(tag, K_K)
        if isinstance(kids, ArrayObject):
            for item in kids:
                if isinstance(item, (DictionaryObject, IndirectObject)):
                    od = _as_dict(item)
                    if od is not None and K_S in od:
                        walk(od)
        elif isinstance(kids, (DictionaryObject, IndirectObject)):
            od = _as_dict(kids)
            if od is not None and K_S in od:
                walk(od)

    # Start traversal at StructTreeRoot children
    rk = _safe_get(sr, K_K)
    if isinstance(rk, ArrayObject):
        for k in rk:
            if isinstance(k, (DictionaryObject, IndirectObject)):
                od = _as_dict(k)
                if od is not None and K_S in od:
                    walk(od)
    elif isinstance(rk, (DictionaryObject, IndirectObject)):
        od = _as_dict(rk)
        if od is not None and K_S in od:
            walk(od)

    return counters

# ---------- Driver ----------

def process_pdf(input_path: str, output_path: str, triggers: List[str], english_lang: str, dry_run: bool, verbose: bool) -> Tuple[bool, Dict[str, int]]:
    if verbose:
        print(f"Processing {input_path}...")

    counters = {
        "struct_root_present": 0,
        "tags_seen": 0,
        "tags_set_english": 0,
        "mcid_checks": 0,
        "mcid_hits": 0,
    }

    try:
        reader = PdfReader(input_path)
        writer = PdfWriter()
        writer.clone_document_from_reader(reader)

        catalog = writer.root_object
        stats = _process_struct_tree_set_english_on_triggers(
            catalog,
            triggers=triggers,
            english_lang=english_lang,
            verbose=verbose
        )
        counters.update(stats)

        changed = counters["tags_set_english"] > 0

        if dry_run:
            if verbose:
                print("  - Dry run: not writing output.")
            return changed, counters

        if verbose:
            print(f"  - Writing output to: {output_path}")
        with open(output_path, "wb") as f:
            writer.write(f)
        if verbose:
            print(f"\nSuccessfully created {output_path}")
        return changed, counters

    except Exception as e:
        print(f"An error occurred while processing {input_path}: {e}", file=sys.stderr)
        return False, counters

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Set /Lang to English for any structure tag whose OWN content (or tag name/metadata) matches trigger words."
    )
    p.add_argument("--pattern", default="*.pdf", help="Glob pattern (default: *.pdf)")
    p.add_argument("--recursive", action="store_true", help="Recurse into subdirectories.")
    p.add_argument("--inplace", action="store_true", help="Overwrite originals in place.")
    p.add_argument("--suffix", default=DEFAULT_SUFFIX, help=f"Output suffix when not --inplace (default: {DEFAULT_SUFFIX})")
    p.add_argument("--triggers", default="copyright,lyrics", help="Comma-separated trigger words (case-insensitive).")
    p.add_argument("--english-lang", default="en-GB", help="Language value to set when matched (default: en-GB).")
    p.add_argument("--dry-run", action="store_true", dest="dry_run", default=False, help="Report changes without writing.")
    p.add_argument("--quiet", action="store_true", help="Reduce logging.")
    return p.parse_args()

def main() -> None:
    args = parse_args()
    verbose = not args.quiet

    # Parse triggers
    triggers = [t.strip() for t in args.triggers.split(",") if t.strip()]
    if verbose:
        print(f"Triggers: {triggers}  |  English: {args.english_lang}")

    cwd = Path.cwd()
    if verbose:
        print(f"Scanning for PDFs in: {cwd}")
        print(f"Pattern: {args.pattern} | Recursive: {args.recursive}\n")

    paths = list(cwd.rglob(args.pattern)) if args.recursive else list(cwd.glob(args.pattern))
    if not paths:
        print("No PDFs found.")
        return

    total = 0
    changed_total = 0
    for p in paths:
        if not p.is_file():
            continue
        total += 1
        out = p if args.inplace else p.with_name(f"{p.stem}{args.suffix}{p.suffix}")
        changed, stats = process_pdf(
            str(p), str(out),
            triggers=triggers, english_lang=args.english_lang,
            dry_run=args.dry_run, verbose=verbose
        )
        if verbose:
            print(
                "--------------------------------------------------\n"
                f"Summary for {p.name}:\n"
                f"  StructTreeRoot present: {stats.get('struct_root_present', 0)}\n"
                f"  Tags seen: {stats.get('tags_seen', 0)}\n"
                f"  MCID checks: {stats.get('mcid_checks', 0)} | MCID hits: {stats.get('mcid_hits', 0)}\n"
                f"  Tags set to English: {stats.get('tags_set_english', 0)}\n"
                f"  Changed: {'Yes' if changed else 'No'}\n"
                "--------------------------------------------------"
            )
        if changed:
            changed_total += 1

    if verbose:
        print(f"All done. Considered {total} PDF(s). Changed {changed_total}.")

if __name__ == "__main__":
    main()
