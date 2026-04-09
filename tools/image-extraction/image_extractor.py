import os
import glob
import fitz  # PyMuPDF
from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from PIL import Image as PilImage
import io

def extract_and_export_to_excel(pdf_folder, excel_filename="Extracted_Images.xlsx"):
    """
    Extracts images from PDFs using PyMuPDF and saves them to an Excel spreadsheet.

    Args:
        pdf_folder (str): The path to the folder containing PDF files.
        excel_filename (str): The name of the output Excel file.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Extracted Images"
    ws.column_dimensions['A'].width = 40
    row = 1
    
    pdf_files = glob.glob(os.path.join(pdf_folder, '*.pdf'))
    
    if not pdf_files:
        print(f"No PDF files found in the directory: {pdf_folder}")
        wb.save(excel_filename)
        return

    for pdf_path in pdf_files:
        pdf_filename = os.path.basename(pdf_path)
        ws.cell(row=row, column=1, value=pdf_filename)
        col = 2
        
        try:
            # Open the PDF with PyMuPDF
            doc = fitz.open(pdf_path)
            
            # Iterate through each page
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Get all image objects on the page
                image_list = page.get_images(full=True)
                
                for img_index, img in enumerate(image_list):
                    try:
                        # Get the image's unique reference number (xref)
                        xref = img[0]
                        # Extract the raw image bytes
                        base_image = doc.extract_image(xref)
                        raw_image_data = base_image["image"]

                        # Process the image data with Pillow
                        image_stream = io.BytesIO(raw_image_data)
                        pil_image = PilImage.open(image_stream)

                        if pil_image.mode != 'RGB':
                            pil_image = pil_image.convert('RGB')

                        # Resize the image
                        max_width = 200
                        max_height = 200
                        ratio = min(max_width / pil_image.width, max_height / pil_image.height)
                        new_size = (int(pil_image.width * ratio), int(pil_image.height * ratio))
                        resized_image = pil_image.resize(new_size, PilImage.Resampling.LANCZOS)
                        
                        # Save to a buffer and insert into Excel
                        resized_stream = io.BytesIO()
                        resized_image.save(resized_stream, format="PNG")
                        resized_stream.seek(0)
                        
                        excel_img = ExcelImage(resized_stream)
                        
                        cell_address = f'{get_column_letter(col)}{row}'
                        ws.row_dimensions[row].height = excel_img.height * 0.75 
                        ws.column_dimensions[get_column_letter(col)].width = excel_img.width / 7
                        
                        ws.add_image(excel_img, cell_address)
                        col += 1
                        
                    except Exception as e:
                        # This will catch errors for specific images, like the ones you saw
                        print(f"Warning: Failed to process an image from {pdf_filename}. Reason: {e}")
                        continue
            doc.close()
        except Exception as e:
            print(f"Error: Could not process file {pdf_filename}. Reason: {e}")
            if col == 2:
                ws.cell(row=row, column=1, value=f"{pdf_filename} (ERROR processing file)")
            row += 1
            continue

        if col > 2:
            row += 1
        else:
            ws.cell(row=row, column=1, value=f"{pdf_filename} (no images found)")
            row += 1

    wb.save(excel_filename)
    print(f"Successfully finished processing. Output saved to '{excel_filename}'.")

# --- SCRIPT EXECUTION ---
pdf_folder_path = "."
output_excel_file = "Extracted_Images.xlsx"
extract_and_export_to_excel(pdf_folder_path, output_excel_file)