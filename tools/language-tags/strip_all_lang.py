#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path
from typing import Any, Dict, Tuple, Set

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    DictionaryObject, ArrayObject, IndirectObject, NameObject
)

K_LANG = NameObject("/Lang")
K_TYPE = NameObject("/Type")
K_SUBTYPE = NameObject("/Subtype")
K_RESOURCES = NameObject("/Resources")
K_XOBJECT = NameObject("/XObject")
K_PROPERTIES = NameObject("/Properties")
K_CONTENTS = NameObject("/Contents")

# ---------- helpers ----------

def _as_obj(x: Any):
    if isinstance(x, IndirectObject):
        try:
            return x.get_object()
        except Exception:
            return None
    return x

def _as_dict(x: Any) -> DictionaryObject | None:
    o = _as_obj(x)
    return o if isinstance(o, DictionaryObject) else None

def _iter_children(val: Any):
    """Yield child objects for recursive traversal."""
    if isinstance(val, IndirectObject):
        try:
            obj = val.get_object()
        except Exception:
            return
        yield obj
    elif isinstance(val, ArrayObject):
        for item in val:
            yield item
    elif isinstance(val, DictionaryObject):
        for v in val.values():
            yield v

def _remove_lang_keys_everywhere(root_catalog: DictionaryObject) -> Dict[str, int]:
    """
    Remove /Lang from every dictionary reachable from the catalog,
    EXCEPT the catalog itself (document-level language).
    """
    counters = {"dicts_visited": 0, "lang_removed": 0}
    seen: Set[int] = set()

    def walk(node: Any, *, is_catalog=False):
        obj = node
        if isinstance(obj, IndirectObject):
            try:
                obj = obj.get_object()
            except Exception:
                return

        if isinstance(obj, DictionaryObject):
            oid = id(obj)
            if oid in seen:
                return
            seen.add(oid)
            counters["dicts_visited"] += 1

            if not is_catalog and K_LANG in obj:
                try:
                    del obj[K_LANG]
                    counters["lang_removed"] += 1
                except Exception:
                    pass

            for child in list(obj.values()):
                walk(child, is_catalog=False)

        elif isinstance(obj, ArrayObject):
            aid = id(obj)
            if aid in seen:
                return
            seen.add(aid)
            for child in obj:
                walk(child, is_catalog=False)

    # preserve catalog /Lang by marking is_catalog=True at root
    walk(root_catalog, is_catalog=True)
    return counters

# Regex scrubber for inline dictionaries in content streams: remove '/Lang <value>'
import re
# Matches: /Lang ( ... )   OR   /Lang < ... >   OR   /Lang /Name
_LANG_KV = re.compile(
    rb'(?P<pre>\s*)/Lang\s*('
    rb'\((?:\\.|[^()])*?\)'        # string literal (handles escaped parens)
    rb'|<[^>]*?>'                  # hex string
    rb'|/[A-Za-z0-9_.\-]+)'        # name object
    rb'(?P<post>\s*)'
)

def _scrub_lang_in_stream_dicts(stream_bytes: bytes) -> tuple[bytes, int]:
    """
    Remove '/Lang <value>' pairs that appear inside inline dictionaries in content streams.
    This is conservative: it deletes the key/value pair wherever it appears.
    """
    # Fast path: if '/Lang' not present, skip
    if b"/Lang" not in stream_bytes:
        return stream_bytes, 0

    new_bytes, n = _LANG_KV.subn(b' ', stream_bytes)
    return new_bytes, n

def _set_stream_data(stream_dict: DictionaryObject, new_data: bytes) -> bool:
    """
    Write bytes back to a stream object using pypdf.
    """
    try:
        # pypdf stream objects have set_data; fall back to private if needed.
        if hasattr(stream_dict, "set_data"):
            stream_dict.set_data(new_data)
            return True
        # Older versions: direct assignment
        stream_dict._data = new_data  # type: ignore[attr-defined]
        return True
    except Exception:
        return False

def _scrub_page_or_xobject_streams(obj: DictionaryObject) -> Dict[str, int]:
    """
    Scrub inline '/Lang' from content streams of a Page or a Form XObject, and recurse into nested XObjects.
    """
    counters = {"streams_scrubbed": 0, "inline_lang_removed": 0}

    # 1) Scrub this object's own /Contents if present
    contents = obj.get(K_CONTENTS)
    if contents is not None:
        if isinstance(contents, ArrayObject):
            for item in contents:
                s = _as_dict(item)
                if s is not None and s.get(K_TYPE) is None and s.get(K_SUBTYPE) is None:
                    # Likely a stream; try to scrub
                    try:
                        old = s.get_data()
                        new, n = _scrub_lang_in_stream_dicts(old)
                        if n > 0 and new != old:
                            if _set_stream_data(s, new):
                                counters["streams_scrubbed"] += 1
                                counters["inline_lang_removed"] += n
                    except Exception:
                        pass
        else:
            s = _as_dict(contents)
            if s is not None:
                try:
                    old = s.get_data()
                    new, n = _scrub_lang_in_stream_dicts(old)
                    if n > 0 and new != old:
                        if _set_stream_data(s, new):
                            counters["streams_scrubbed"] += 1
                            counters["inline_lang_removed"] += n
                except Exception:
                    pass

    # 2) Recurse into XObjects and scrub their content streams
    res = _as_dict(obj.get(K_RESOURCES))
    if res is not None:
        # Remove /Lang keys from /Properties dictionaries (they’re normal dicts and will also be hit by global purge)
        # but we still need to chase XObjects for nested content streams.
        xobj = _as_dict(res.get(K_XOBJECT))
        if xobj is not None:
            for name, x in list(xobj.items()):
                xdict = _as_dict(x)
                if xdict is None:
                    continue
                subtype = xdict.get(K_SUBTYPE)
                if subtype == NameObject("/Form"):
                    sub_counts = _scrub_page_or_xobject_streams(xdict)
                    counters["streams_scrubbed"] += sub_counts["streams_scrubbed"]
                    counters["inline_lang_removed"] += sub_counts["inline_lang_removed"]

    return counters

def _iter_pages(root_catalog: DictionaryObject):
    """Yield Page dictionaries via the page tree."""
    pages = _as_dict(root_catalog.get(NameObject("/Pages")))
    if pages is None:
        return
    stack = [pages]
    while stack:
        node = _as_dict(stack.pop())
        if node is None:
            continue
        kids = _as_obj(node.get(NameObject("/Kids")))
        if not isinstance(kids, ArrayObject):
            continue
        for kid in kids:
            kd = _as_dict(kid)
            if kd is None:
                continue
            typ = kd.get(K_TYPE)
            if typ == NameObject("/Page"):
                yield kd
            elif typ == NameObject("/Pages"):
                stack.append(kd)

# ---------- main ops ----------

def process_pdf(input_path: str, output_path: str, dry_run: bool = False, verbose: bool = True) -> Tuple[bool, Dict[str, int]]:
    if verbose:
        print(f"Processing {input_path}...")

    counters = {
        "dicts_visited": 0,
        "lang_removed_in_dicts": 0,
        "streams_scrubbed": 0,
        "inline_lang_removed": 0,
        "kept_doc_lang": 0
    }

    try:
        reader = PdfReader(input_path)
        writer = PdfWriter()
        writer.clone_document_from_reader(reader)

        catalog = writer.root_object
        if K_LANG in catalog:
            counters["kept_doc_lang"] = 1  # we leave it as-is

        # 1) Remove /Lang from every dictionary except the catalog
        purge_stats = _remove_lang_keys_everywhere(catalog)
        counters["dicts_visited"] = purge_stats["dicts_visited"]
        counters["lang_removed_in_dicts"] = purge_stats["lang_removed"]

        # 2) Scrub inline /Lang inside content streams (pages + nested form XObjects)
        for page in _iter_pages(catalog):
            sub = _scrub_page_or_xobject_streams(page)
            counters["streams_scrubbed"] += sub["streams_scrubbed"]
            counters["inline_lang_removed"] += sub["inline_lang_removed"]

        changed = (counters["lang_removed_in_dicts"] + counters["inline_lang_removed"]) > 0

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
        description="Remove ALL /Lang from a PDF except the document-level language on the Catalog. Also scrubs inline /Lang in content streams."
    )
    p.add_argument("--pattern", default="*.pdf", help="Glob pattern (default: *.pdf)")
    p.add_argument("--recursive", action="store_true", help="Recurse into subdirectories.")
    p.add_argument("--inplace", action="store_true", help="Overwrite originals in place.")
    p.add_argument("--suffix", default="_custom_lang_removed", help="Suffix for output files when not using --inplace.")
    p.add_argument("--dry-run", action="store_true", help="Report changes without writing.")
    p.add_argument("--quiet", action="store_true", help="Reduce logging.")
    return p.parse_args()

def main() -> None:
    args = parse_args()
    verbose = not args.quiet

    cwd = Path.cwd()
    if verbose:
        print(f"Scanning for PDFs in: {cwd}")
        print(f"Pattern: {args.pattern} | Recursive: {args.recursive}\n")

    paths = list(cwd.rglob(args.pattern)) if args.recursive else list(cwd.glob(args.pattern))
    if not paths:
        print("No PDFs found.")
        return

    total = 0
    changed = 0
    for p in paths:
        if not p.is_file():
            continue
        total += 1
        out = p if args.inplace else p.with_name(f"{p.stem}{args.suffix}{p.suffix}")
        did_change, c = process_pdf(str(p), str(out), dry_run=args.dry_run, verbose=verbose)
        if verbose:
            print(
                "--------------------------------------------------\n"
                f"Summary for {p.name}:\n"
                f"  Dicts visited: {c['dicts_visited']}\n"
                f"  /Lang removed in dictionaries: {c['lang_removed_in_dicts']}\n"
                f"  Streams scrubbed: {c['streams_scrubbed']}\n"
                f"  Inline /Lang removals (content): {c['inline_lang_removed']}\n"
                f"  Kept document /Lang on Catalog: {c['kept_doc_lang']}\n"
                f"  Changed: {'Yes' if did_change else 'No'}\n"
                "--------------------------------------------------"
            )
        if did_change:
            changed += 1

    if verbose:
        print(f"All done. Considered {total} PDF(s). Changed {changed}.")

if __name__ == "__main__":
    main()
