import fitz  # PyMuPDF
import pikepdf
import os
import csv
import re

def safe_decode(val):
    """Safely decode values to string."""
    if isinstance(val, bytes):
        return val.decode("utf-8", errors="ignore").strip()
    if isinstance(val, str):
        return val.strip()
    return str(val)

# -------------------------------
# Form Field Extraction (PyMuPDF)
# -------------------------------
def extract_form_fields(pdf_path):
    results = []
    try:
        doc = fitz.open(pdf_path)
        for page_num, page in enumerate(doc, start=1):
            if page.widgets():
                for widget in page.widgets():
                    tooltip = safe_decode(getattr(widget, "tooltip", "")) or safe_decode(getattr(widget, "field_label", ""))
                    if tooltip:
                        results.append({
                            "File Path": pdf_path,
                            "Page Number": page_num,
                            "Type": "Form Field",
                            "Identifier": safe_decode(widget.field_name),
                            "Alt Text": tooltip
                        })
        doc.close()
    except Exception as e:
        print(f"❌ PyMuPDF form field error on {pdf_path}: {e}")
    return results

# -------------------------------
# Brute-Force /Alt Extraction
# -------------------------------
def extract_alt_text_bruteforce(pdf_path):
    results = []
    try:
        with pikepdf.open(pdf_path) as pdf:
            struct_tree = pdf.Root.get("/StructTreeRoot")
            if struct_tree is None:
                return results

            struct_str = str(struct_tree)
            matches = re.findall(r'"/Alt":\s*"([^"]+)"', struct_str)
            for i, alt_text in enumerate(matches, start=1):
                results.append({
                    "File Path": pdf_path,
                    "Page Number": "",  # Optional: could parse "/Pg" if needed
                    "Type": "Figure Alt (Brute Force)",
                    "Identifier": f"Figure {i}",
                    "Alt Text": alt_text
                })
    except Exception as e:
        print(f"❌ PikePDF /Alt extraction error on {pdf_path}: {e}")
    return results

# -------------------------------
# Process Folder and Export CSV
# -------------------------------
def process_folder(root_folder, output_csv_path, no_alt_text_report_path):
    all_results = []
    all_processed = []
    files_with_data = set()

    for dirpath, _, filenames in os.walk(root_folder):
        for filename in filenames:
            if filename.lower().endswith(".pdf"):
                pdf_path = os.path.join(dirpath, filename)
                all_processed.append(pdf_path)
                print(f"🔍 Processing {pdf_path}")

                # Extract form fields and /Alt text
                form_data = extract_form_fields(pdf_path)
                alt_data = extract_alt_text_bruteforce(pdf_path)

                if form_data or alt_data:
                    files_with_data.add(pdf_path)
                    all_results.extend(form_data)
                    all_results.extend(alt_data)

    # Save CSV with quoting/escape fix
    if all_results:
        headers = ["File Path", "Page Number", "Type", "Identifier", "Alt Text"]
        try:
            with open(output_csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f, 
                    fieldnames=headers,
                    quoting=csv.QUOTE_ALL,   # quote all fields
                    escapechar='\\'          # escape special chars like quotes
                )
                writer.writeheader()
                writer.writerows(all_results)
            print(f"\n✅ Saved combined results to {output_csv_path}")
        except Exception as e:
            print(f"❌ Error writing CSV: {e}")
    else:
        print("\nℹ️ No form fields or /Alt text found in any PDFs.")

    # Missing alt text report
    files_without = [f for f in all_processed if f not in files_with_data]
    if files_without:
        try:
            with open(no_alt_text_report_path, "w", encoding="utf-8") as f:
                f.write("PDFs with no detectable form fields or /Alt text:\n\n")
                for path in files_without:
                    f.write(f"{path}\n")
            print(f"⚠️ {len(files_without)} file(s) had no alt text or form fields. Report saved to {no_alt_text_report_path}")
        except Exception as e:
            print(f"❌ Could not write missing alt text report: {e}")

# -------------------------------
# Main
# -------------------------------
if __name__ == "__main__":
    folder = input("Enter folder path containing PDFs: ").strip()
    if os.path.isdir(folder):
        process_folder(
            folder,
            "alt_text_combined_report.csv",
            "report_missing_alt_text_combined.txt"
        )
    else:
        print("❌ Invalid folder path")
