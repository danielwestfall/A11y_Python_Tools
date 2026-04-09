import os
import fitz  # PyMuPDF
import csv
from datetime import datetime

def check_pdf_tags_to_csv_with_details(root_folder, output_file='a11y_pdf_resultsa1.csv'):
    """
    Scans PDFs in a folder (recursively), checks accessibility tags, form fields, metadata,
    encryption status, and writes the results to a CSV file.
    """
    if not os.path.isdir(root_folder):
        print(f"Error: Folder not found at '{root_folder}'")
        return

    print(f"Checking PDFs and writing detailed results to '{output_file}'...")

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'File Path', 'Page Count', 'Title', 'Author', 'Created Date',
            'Is Tagged', 'Has Form Fields', 'Is Encrypted', 'Error'
        ])

        for dirpath, _, filenames in os.walk(root_folder):
            for filename in filenames:
                if not filename.lower().endswith('.pdf'):
                    continue

                file_path = os.path.join(dirpath, filename)

                # Defaults
                page_count = 'N/A'
                title = ''
                author = ''
                created_date = ''
                is_tagged = 'No'
                has_form_fields = 'No'
                is_encrypted = 'No'
                error_message = ''

                try:
                    doc = fitz.open(file_path)

                    # Encrypted check
                    if doc.is_encrypted:
                        is_encrypted = 'Yes'
                        if not doc.authenticate(""):
                            raise Exception("Encrypted PDF - password protected")
                    else:
                        is_encrypted = 'No'

                    with doc:
                        # --- Page count ---
                        page_count = doc.page_count

                        # --- Check if tagged (accessibility) ---
                        # First try has_structtree, fallback to catalog method
                        is_tagged = 'Yes' if doc.has_structtree() else 'No'
                        if is_tagged == 'No' and doc.catalog.get('StructTreeRoot'):
                            is_tagged = 'Yes'

                        # --- Form fields check ---
                        # Check for form fields
                        has_form_fields = 'Yes' if doc.widgets() else 'No'

                        # --- Metadata ---
                        metadata = doc.metadata or {}
                        print(f"Metadata for {file_path}: {metadata}")  # Debugging line to print metadata
                        title = metadata.get('title') or ''
                        author = metadata.get('author') or ''
                        created_date = ''

                        # --- Creation date parsing ---
                        date_str = metadata.get('creationDate') or ''
                        if date_str.startswith("D:"):  # PDF date format
                            try:
                                created_date = datetime.strptime(date_str[2:10], '%Y%m%d').strftime('%Y-%m-%d')
                            except ValueError:
                                created_date = date_str  # fallback to raw value
                        else:
                            created_date = date_str

                except Exception as e:
                    error_message = str(e)

                # Write row to CSV
                writer.writerow([
                    file_path, page_count, title, author, created_date,
                    is_tagged, has_form_fields, is_encrypted, error_message
                ])

    print("Done.")

# --- How to use ---
folder_to_check = r'C:\Users\DanielW1814\Desktop\Spanish PDFs'  # Change this to your folder
check_pdf_tags_to_csv_with_details(folder_to_check)
