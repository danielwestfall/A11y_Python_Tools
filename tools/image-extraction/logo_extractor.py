import os
import glob
import fitz  # PyMuPDF
from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from PIL import Image as PilImage
import io

def capture_logos_to_excel(pdf_folder, excel_filename="Extracted_Logos.xlsx"):
    """
    Finds all PDFs, captures a 2x2 inch image from the top-left corner of each page,
    and saves the results to an Excel spreadsheet.
    """
    # 1. SETUP THE EXCEL WORKBOOK
    wb = Workbook()
    ws = wb.active
    ws.title = "Extracted Logos"
    ws.column_dimensions['A'].width = 50 # Set width for the filename column
    excel_row = 1
    
    # Define the capture area (2x2 inches = 144x144 points)
    capture_rect = fitz.Rect(0, 0, 144, 144) # <-- THIS LINE IS UPDATED

    # 2. FIND ALL PDF FILES
    search_pattern = os.path.join(pdf_folder, '**', '*.pdf')
    pdf_files = glob.glob(search_pattern, recursive=True)

    if not pdf_files:
        print(f"No PDF files found in '{pdf_folder}' or its subdirectories.")
        wb.save(excel_filename)
        return

    print(f"Found {len(pdf_files)} PDF(s). Processing...")

    # 3. PROCESS EACH PDF FILE
    for pdf_path in pdf_files:
        pdf_filename = os.path.relpath(pdf_path, pdf_folder)
        ws.cell(row=excel_row, column=1, value=pdf_filename)
        
        # Start placing images in the second column
        excel_col = 2
        
        try:
            doc = fitz.open(pdf_path)
            # Process each page in the current PDF
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(clip=capture_rect, dpi=150)

                # If the captured area is not blank
                if len(set(pix.samples)) > 1:
                    # 4. CONVERT & RESIZE THE IMAGE
                    img_bytes = pix.tobytes("png")
                    image_stream = io.BytesIO(img_bytes)
                    
                    pil_img = PilImage.open(image_stream)
                    pil_img.thumbnail((90, 90)) # Resize to a 90x90 thumbnail

                    resized_stream = io.BytesIO()
                    pil_img.save(resized_stream, format="PNG")
                    resized_stream.seek(0)

                    # 5. ADD IMAGE TO EXCEL CELL
                    excel_img = ExcelImage(resized_stream)
                    cell_address = f'{get_column_letter(excel_col)}{excel_row}'
                    
                    ws.add_image(excel_img, cell_address)
                    ws.row_dimensions[excel_row].height = 70
                    ws.column_dimensions[get_column_letter(excel_col)].width = 15

                    excel_col += 1
            doc.close()

        except Exception as e:
            print(f"Could not fully process '{pdf_path}'. Reason: {e}")
            ws.cell(row=excel_row, column=2, value=f"Error: {e}")

        # Move to the next row for the next PDF file
        excel_row += 1

    # 6. SAVE THE EXCEL FILE
    wb.save(excel_filename)
    print(f"\nProcessing complete. Spreadsheet saved as '{excel_filename}'.")

# --- SCRIPT EXECUTION ---
source_pdf_folder = "."
capture_logos_to_excel(source_pdf_folder)