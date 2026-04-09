import os
import glob
import fitz  # PyMuPDF
from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from PIL import Image as PilImage
import io

def add_image_to_cell(image_bytes, ws, row, col):
    """
    Helper function to resize image bytes and add them to a worksheet cell.
    """
    try:
        image_stream = io.BytesIO(image_bytes)
        pil_img = PilImage.open(image_stream)
        if pil_img.mode not in ['RGB', 'RGBA']:
            pil_img = pil_img.convert('RGB')
        pil_img.thumbnail((90, 90))
        resized_stream = io.BytesIO()
        pil_img.save(resized_stream, format="PNG")
        resized_stream.seek(0)
        excel_img = ExcelImage(resized_stream)
        cell_address = f'{get_column_letter(col)}{row}'
        ws.add_image(excel_img, cell_address)
        ws.row_dimensions[row].height = 70
        ws.column_dimensions[get_column_letter(col)].width = 15
        return True
    except Exception as e:
        print(f"    - Warning: Could not process an image object. Reason: {e}")
        return False

def process_pdfs_by_folder(root_folder):
    """
    Finds all PDFs and creates a separate spreadsheet for each folder's results.
    """
    # 1. FIND ALL PDFS RECURSIVELY
    search_pattern = os.path.join(root_folder, '**', '*.pdf')
    all_pdf_files = glob.glob(search_pattern, recursive=True)

    if not all_pdf_files:
        print(f"No PDF files found in '{root_folder}' or its subdirectories.")
        return

    # 2. GROUP PDFS BY THEIR PARENT FOLDER
    pdfs_by_folder = {}
    for pdf_path in all_pdf_files:
        folder_path = os.path.dirname(pdf_path)
        if folder_path not in pdfs_by_folder:
            pdfs_by_folder[folder_path] = []
        pdfs_by_folder[folder_path].append(pdf_path)
    
    print(f"Found PDFs in {len(pdfs_by_folder)} different folder(s).")

    # 3. PROCESS EACH FOLDER GROUP
    for folder_path, pdfs_in_folder in pdfs_by_folder.items():
        # Determine a clean name for the Excel file
        if folder_path == '' or folder_path == '.':
            folder_name = 'root_level'
        else:
            folder_name = os.path.basename(folder_path)
        excel_filename = f"{folder_name}_Output.xlsx"
        
        print(f"\nProcessing folder: '{folder_path}' -> Creating '{excel_filename}'")

        # Create a new workbook for this folder
        wb = Workbook()
        ws = wb.active
        ws.title = folder_name
        ws.column_dimensions['A'].width = 50
        excel_row = 1
        
        capture_rect = fitz.Rect(0, 0, 144, 144) # 2x2 inch area

        # Process all PDFs belonging to this folder
        for pdf_path in pdfs_in_folder:
            pdf_filename = os.path.basename(pdf_path)
            ws.cell(row=excel_row, column=1, value=pdf_filename)
            excel_col = 2
            
            try:
                doc = fitz.open(pdf_path)
                # PART A: Capture corner screenshots
                for page in doc:
                    pix = page.get_pixmap(clip=capture_rect, dpi=150)
                    if len(set(pix.samples)) > 1:
                        if add_image_to_cell(pix.tobytes("png"), ws, excel_row, excel_col):
                            excel_col += 1

                # PART B: Extract embedded images
                for page in doc:
                    for img in page.get_images(full=True):
                        xref = img[0]
                        base_image = doc.extract_image(xref)
                        if add_image_to_cell(base_image["image"], ws, excel_row, excel_col):
                            excel_col += 1
                doc.close()
            except Exception as e:
                print(f"  - ERROR: Could not process '{pdf_path}'. Reason: {e}")
                ws.cell(row=excel_row, column=2, value=f"Error: {e}")
            
            excel_row += 1

        # Save the completed spreadsheet for this folder
        wb.save(excel_filename)
        print(f"Finished processing folder. Saved '{excel_filename}'.")

# --- SCRIPT EXECUTION ---
source_pdf_folder = "."
process_pdfs_by_folder(source_pdf_folder)