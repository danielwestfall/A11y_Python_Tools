#!/usr/bin/env python3
"""
Dump accessibility-relevant data from PDFs: form field names, tooltips (/TU), values,
annotation contents, /Alt and /ActualText found via pikepdf structure inspection.

Writes a CSV with one row per discovered item.

Usage:
  python dump_pdf_accessibility.py --input "C:\path\to\folder" --out "accessibility_dump.csv"
"""

import os
import re
import csv
import argparse
from typing import List


def safe_str(v):
    try:
        if v is None:
            return ""
        return str(v).strip()
    except Exception:
        return ""


def pikepdf_obj_to_str(o):
    """Normalize pikepdf Name/String objects to plain text.

    pikepdf.Name often prints like '/Yes' — strip the leading slash so the
    export/appearance name becomes human-friendly. Fallback to safe_str.
    """
    try:
        if o is None:
            return ''
        s = str(o)
        # Names in pikepdf are printed with a leading slash, e.g. '/Yes'
        if s.startswith('/'):
            return s[1:]
        return s
    except Exception:
        return safe_str(o)


def extract_with_pymupdf(pdf_path):
    """Use PyMuPDF to extract form widgets and annotations."""
    results = []
    try:
        import fitz
    except Exception as e:
        print(f"[WARN] PyMuPDF not available: {e}")
        return results

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        print(f"[WARN] Could not open with PyMuPDF: {pdf_path}: {e}")
        return results

    for pno in range(doc.page_count):
        try:
            page = doc.load_page(pno)
        except Exception as e:
            print(f"[WARN] could not load page {pno+1} in {pdf_path}: {e}")
            continue

        # Form widgets
        try:
            widgets = page.widgets()
            if widgets:
                for w in widgets:
                    results.append({
                        'File Path': pdf_path,
                        'Page Number': pno+1,
                        'Type': 'Form Field',
                        'Identifier': safe_str(getattr(w, 'field_name', '')),
                        'ObjectID': '',
                        'Field Type': safe_str(getattr(w, 'field_type', '')),
                        'Value': safe_str(getattr(w, 'field_value', '')),
                        'Alt/Tooltip': safe_str(getattr(w, 'tooltip', '') or getattr(w, 'field_label', '')),
                        'Source': 'PyMuPDF'
                    })
        except Exception as e:
            # widgets() can raise on some PDFs
            pass

        # Annotations
        try:
            for annot in page.annots() or []:
                info = annot.info
                content = safe_str(info.get('content') or info.get('title') or info.get('subject'))
                subtype = safe_str(annot.type[0]) if hasattr(annot, 'type') else safe_str(info.get('type'))
                name = safe_str(info.get('name') or info.get('title') or '')
                results.append({
                    'File Path': pdf_path,
                    'Page Number': pno+1,
                    'Type': f'Annotation ({subtype})',
                    'Identifier': name,
                    'ObjectID': '',
                    'Field Type': '',
                    'Value': '',
                    'Alt/Tooltip': content,
                    'Source': 'PyMuPDF'
                })
        except Exception:
            pass

    try:
        doc.close()
    except Exception:
        pass

    return results


def extract_with_pikepdf(pdf_path):
    """Use pikepdf to brute-force search for /Alt and /ActualText in the structure tree and objects."""
    results = []
    try:
        import pikepdf
    except Exception as e:
        print(f"[WARN] pikepdf not available: {e}")
        return results

    try:
        with pikepdf.open(pdf_path) as pdf:
            # Try StructTreeRoot
            try:
                struct = pdf.Root.get('/StructTreeRoot')
                if struct is not None:
                    s = str(struct)
                    # /Alt
                    for i, m in enumerate(re.findall(r'"/Alt"\s*:\s*"([^"]+)"', s), start=1):
                        results.append({
                            'File Path': pdf_path,
                            'Page Number': '',
                            'Type': 'Figure Alt (pikepdf)',
                            'Identifier': f'Alt_{i}',
                            'ObjectID': '',
                            'Field Type': '',
                            'Value': '',
                            'Alt/Tooltip': safe_str(m),
                            'Source': 'pikepdf-Struct'
                        })
                    # /ActualText
                    for i, m in enumerate(re.findall(r'"/ActualText"\s*:\s*"([^"]+)"', s), start=1):
                        results.append({
                            'File Path': pdf_path,
                            'Page Number': '',
                            'Type': 'ActualText (pikepdf)',
                            'Identifier': f'ActualText_{i}',
                            'ObjectID': '',
                            'Field Type': '',
                            'Value': '',
                            'Alt/Tooltip': safe_str(m),
                            'Source': 'pikepdf-Struct'
                        })
            except Exception:
                pass

            # Also scan all objects for /Alt or /ActualText fields
            try:
                for obj in pdf.objects:
                    try:
                        if isinstance(obj, pikepdf.Dictionary):
                            if '/Alt' in obj:
                                alt = safe_str(obj['/Alt'])
                                results.append({
                                    'File Path': pdf_path,
                                    'Page Number': '',
                                    'Type': 'Figure Alt (pikepdf-obj)',
                                    'Identifier': '',
                                    'ObjectID': f"{obj.objgen[0]} {obj.objgen[1]}",
                                    'Field Type': '',
                                    'Value': '',
                                    'Alt/Tooltip': alt,
                                    'Source': 'pikepdf-Obj'
                                })
                            if '/ActualText' in obj:
                                at = safe_str(obj['/ActualText'])
                                results.append({
                                    'File Path': pdf_path,
                                    'Page Number': '',
                                    'Type': 'ActualText (pikepdf-obj)',
                                    'Identifier': '',
                                    'ObjectID': f"{obj.objgen[0]} {obj.objgen[1]}",
                                    'Field Type': '',
                                    'Value': '',
                                    'Alt/Tooltip': at,
                                    'Source': 'pikepdf-Obj'
                                })
                            # Form field tooltip /TU and value entries in AcroForm
                            if '/TU' in obj:
                                tu = safe_str(obj['/TU'])
                                results.append({
                                    'File Path': pdf_path,
                                    'Page Number': '',
                                    'Type': 'Form Tooltip (pikepdf-obj)',
                                    'Identifier': safe_str(obj.get('/T','')),
                                    'ObjectID': f"{obj.objgen[0]} {obj.objgen[1]}",
                                    'Field Type': '',
                                    'Value': '',
                                    'Alt/Tooltip': tu,
                                    'Source': 'pikepdf-Obj'
                                })
                            # Field values may appear under /V
                            if '/V' in obj:
                                v = safe_str(obj['/V'])
                                results.append({
                                    'File Path': pdf_path,
                                    'Page Number': '',
                                    'Type': 'Form Value (pikepdf-obj)',
                                    'Identifier': safe_str(obj.get('/T','')),
                                    'ObjectID': f"{obj.objgen[0]} {obj.objgen[1]}",
                                    'Field Type': '',
                                    'Value': v,
                                    'Alt/Tooltip': '',
                                    'Source': 'pikepdf-Obj'
                                })
                    except Exception:
                        continue
            except Exception:
                pass

            # Inspect AcroForm Fields for button/radio selection stored at field level
            try:
                af = pdf.Root.get('/AcroForm')
                if af is not None:
                    fields = af.get('/Fields', [])
                    for fref in fields:
                        try:
                            f = fref.get_object()
                        except Exception:
                            # sometimes the field is already a direct dict
                            f = fref
                        try:
                            ft = f.get('/FT')
                            name = safe_str(f.get('/T',''))
                            # Button fields include checkboxes and radio buttons
                            if ft == pikepdf.Name('/Btn'):
                                # Field-level tooltip (/TU) -- capture as the group's tooltip if present
                                if '/TU' in f:
                                    tu_val = pikepdf_obj_to_str(f['/TU'])
                                    if tu_val:
                                        results.append({
                                            'File Path': pdf_path,
                                            'Page Number': '',
                                            'Type': 'Form Tooltip (pikepdf-AcroForm)',
                                            'Identifier': name,
                                            'ObjectID': '',
                                            'Field Type': '',
                                            'Value': '',
                                            'Alt/Tooltip': tu_val,
                                            'Source': 'pikepdf-AcroForm'
                                        })
                                # Field-level value (V) indicates the selected choice for radio groups
                                if '/V' in f:
                                    v = pikepdf_obj_to_str(f['/V'])
                                    results.append({
                                        'File Path': pdf_path,
                                        'Page Number': '',
                                        'Type': 'Form Button (pikepdf-AcroForm)',
                                        'Identifier': name,
                                        'ObjectID': '',
                                        'Field Type': '',
                                        # Normalize value names (remove leading slash if present)
                                        'Value': v,
                                        'Alt/Tooltip': '',
                                        'Source': 'pikepdf-AcroForm'
                                    })
                                # If no /V at the field level, check kids (widgets) for an /AS (appearance state)
                                kids = f.get('/Kids', [])
                                # Collect available appearance-state keys (choices) from kids' /AP /N dictionaries
                                choices = []
                                for k in kids:
                                    try:
                                        kid = k.get_object()
                                    except Exception:
                                        kid = k
                                    try:
                                        # Inspect appearance dictionary for choice names
                                        ap = kid.get('/AP')
                                        if ap is not None:
                                            # The normal appearances are under /N
                                            n = ap.get('/N')
                                            # n is usually a dictionary mapping names like /Off, /Yes -> XObject
                                            if isinstance(n, pikepdf.Dictionary):
                                                for key in n.keys():
                                                    try:
                                                        choices.append(pikepdf_obj_to_str(key))
                                                    except Exception:
                                                        choices.append(safe_str(key))

                                        # Widget-level tooltip (/TU) may also exist on the kid
                                        if '/TU' in kid:
                                            try:
                                                kid_tu = pikepdf_obj_to_str(kid['/TU'])
                                                if kid_tu:
                                                    results.append({
                                                        'File Path': pdf_path,
                                                        'Page Number': '',
                                                        'Type': 'Form Tooltip (pikepdf-Kid)',
                                                        'Identifier': name,
                                                        'ObjectID': f"{kid.objgen[0]} {kid.objgen[1]}" if hasattr(kid, 'objgen') else '',
                                                        'Field Type': '',
                                                        'Value': '',
                                                        'Alt/Tooltip': kid_tu,
                                                        'Source': 'pikepdf-AcroForm'
                                                    })
                                            except Exception:
                                                pass
                                        if '/AS' in kid:
                                            as_state = kid['/AS']
                                            # Appearance states are Names like /Off or /ChoiceName
                                            astr = pikepdf_obj_to_str(as_state)
                                            if astr and astr != 'Off':
                                                results.append({
                                                    'File Path': pdf_path,
                                                    'Page Number': '',
                                                    'Type': 'Form Button (pikepdf-Kid-AS)',
                                                    'Identifier': name,
                                                    'ObjectID': f"{kid.objgen[0]} {kid.objgen[1]}" if hasattr(kid, 'objgen') else '',
                                                    'Field Type': '',
                                                    'Value': astr,
                                                    'Alt/Tooltip': '',
                                                    'Source': 'pikepdf-AcroForm'
                                                })
                                    except Exception:
                                        continue
                                # If we discovered any choice names, add them as an extra row so
                                # reviewers can see the mapping between appearance keys and the field.
                                if choices:
                                    results.append({
                                        'File Path': pdf_path,
                                        'Page Number': '',
                                        'Type': 'Form Button Choices (pikepdf-AcroForm)',
                                        'Identifier': name,
                                        'ObjectID': '',
                                        'Field Type': '',
                                        'Value': ','.join(sorted(set(choices))),
                                        'Alt/Tooltip': '',
                                        'Source': 'pikepdf-AcroForm'
                                    })
                            else:
                                # Capture text field default value if present
                                if '/V' in f:
                                    v = safe_str(f['/V'])
                                    if v:
                                        results.append({
                                            'File Path': pdf_path,
                                            'Page Number': '',
                                            'Type': 'Form Value (pikepdf-AcroForm)',
                                            'Identifier': name,
                                            'ObjectID': '',
                                            'Field Type': '',
                                            'Value': v,
                                            'Alt/Tooltip': '',
                                            'Source': 'pikepdf-AcroForm'
                                        })
                        except Exception:
                            continue
            except Exception:
                pass

    except Exception as e:
        print(f"[WARN] pikepdf error on {pdf_path}: {e}")

    return results


def process_folder(folder, out_csv):
    rows: List[dict] = []
    pdf_count = 0
    for dirpath, _, filenames in os.walk(folder):
        for fn in filenames:
            if fn.lower().endswith('.pdf'):
                pdf_count += 1
                path = os.path.join(dirpath, fn)
                print(f"Processing: {path}")
                rows.extend(extract_with_pymupdf(path))
                rows.extend(extract_with_pikepdf(path))

    if not rows:
        print("No accessibility items found.")
    else:
        fieldnames = ['File Path','Page Number','Type','Identifier','ObjectID','Field Type','Value','Alt/Tooltip','Source']
        try:
            # Use a safe CSV writer configuration: set an escapechar and ensure all
            # values are converted to plain strings. Some PDFs contain characters
            # that trigger csv writer errors if left as non-str types.
            with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
                writer = csv.DictWriter(fh, fieldnames=fieldnames,
                                        quoting=csv.QUOTE_MINIMAL,
                                        escapechar='\\',
                                        doublequote=True)
                writer.writeheader()
                for r in rows:
                    writer.writerow({k: safe_str(r.get(k, '')) for k in fieldnames})
            print(f"Wrote CSV: {out_csv} (items: {len(rows)}, PDFs scanned: {pdf_count})")
        except Exception as e:
            print(f"Could not write CSV: {e}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', '-i', required=True, help='Folder to scan (recursively)')
    p.add_argument('--out', '-o', required=False, help='CSV output path', default='accessibility_dump.csv')
    args = p.parse_args()

    folder = os.path.abspath(args.input)
    if not os.path.isdir(folder):
        print(f"Input folder not found: {folder}")
        return

    out_csv = os.path.abspath(args.out)
    process_folder(folder, out_csv)


if __name__ == '__main__':
    main()
